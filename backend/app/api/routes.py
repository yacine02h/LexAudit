import asyncio
import json
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel

from app.graph.nodes import list_rulesets
from app.graph.workflow import audit_graph
from app.services.parser import extract_text_from_bytes

router = APIRouter(prefix="/api", tags=["audit"])

# In-memory store for initial upload payloads before SSE stream starts
_PENDING_JOBS: Dict[str, Dict[str, Any]] = {}


class RedlineUpdate(BaseModel):
    id: str
    status: str  # approved | rejected | edited | pending
    suggested_text: Optional[str] = None
    reviewer_note: Optional[str] = None


class ReviewRequest(BaseModel):
    decision: str = "approve"  # approve | revise
    feedback: Optional[str] = None
    redline_updates: List[RedlineUpdate] = []


def _format_sse(event: str, data: Dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _serialize_snapshot(thread_id: str) -> Dict[str, Any]:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = audit_graph.get_state(config)
    values = snapshot.values or {}
    next_nodes = list(snapshot.next) if snapshot.next else []
    status = "completed"
    if "human_review" in next_nodes:
        status = "awaiting_review"
    elif next_nodes:
        status = "running"
    elif not values:
        status = "pending"

    return {
        "thread_id": thread_id,
        "status": status,
        "next_nodes": next_nodes,
        "filename": values.get("filename", ""),
        "contract_type": values.get("contract_type", ""),
        "ruleset_id": values.get("ruleset_id", ""),
        "ruleset_name": values.get("ruleset_name", ""),
        "clauses": values.get("clauses", []),
        "redlines": values.get("redlines", []),
        "events": values.get("events", []),
        "final_report": values.get("final_report"),
    }


@router.get("/rulesets")
async def get_rulesets():
    return {"rulesets": list_rulesets()}


@router.post("/audit/upload")
async def upload_contract(
    file: Optional[UploadFile] = File(default=None),
    raw_text: Optional[str] = Form(default=None),
    filename: Optional[str] = Form(default=None),
    ruleset_id: Optional[str] = Form(default=""),
):
    text = ""
    resolved_name = filename or "contract.txt"

    if file is not None:
        content = await file.read()
        resolved_name = file.filename or resolved_name
        text = extract_text_from_bytes(resolved_name, content)
    elif raw_text:
        text = raw_text.strip()

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Please upload a non-empty PDF/DOCX/TXT file or provide contract text.",
        )

    thread_id = str(uuid.uuid4())
    _PENDING_JOBS[thread_id] = {
        "thread_id": thread_id,
        "filename": resolved_name,
        "raw_text": text,
        "ruleset_id": (ruleset_id or "").strip(),
        "events": [],
    }

    return {
        "thread_id": thread_id,
        "filename": resolved_name,
        "ruleset_id": ruleset_id or "auto",
        "status": "created",
    }


@router.get("/audit/{thread_id}/stream")
async def stream_audit(thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    job = _PENDING_JOBS.pop(thread_id, None)

    async def event_generator():
        try:
            if job is not None:
                input_payload: Any = job
            else:
                snapshot = audit_graph.get_state(config)
                if not snapshot.values:
                    yield _format_sse("error", {"detail": "Audit thread not found."})
                    return
                if not snapshot.next:
                    yield _format_sse("completed", _serialize_snapshot(thread_id))
                    return
                input_payload = None

            for chunk in audit_graph.stream(input_payload, config=config, stream_mode="updates"):
                for node_name, node_output in chunk.items():
                    if node_name == "__interrupt__":
                        continue
                    node_events = (node_output or {}).get("events", [])
                    yield _format_sse(
                        "node_update",
                        {
                            "node": node_name,
                            "events": node_events,
                        },
                    )
                    await asyncio.sleep(0.05)

            state_data = _serialize_snapshot(thread_id)
            if state_data["status"] == "awaiting_review":
                yield _format_sse("hitl_required", state_data)
            else:
                yield _format_sse("completed", state_data)
        except Exception as exc:
            yield _format_sse("error", {"detail": str(exc)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/audit/{thread_id}/state")
async def get_audit_state(thread_id: str):
    state_data = _serialize_snapshot(thread_id)
    if state_data["status"] == "pending" and thread_id not in _PENDING_JOBS:
        raise HTTPException(status_code=404, detail="Audit thread not found.")
    return state_data


@router.post("/audit/{thread_id}/review")
async def submit_human_review(thread_id: str, payload: ReviewRequest):
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = audit_graph.get_state(config)
    if not snapshot.values:
        raise HTTPException(status_code=404, detail="Audit thread not found.")

    current_redlines = list(snapshot.values.get("redlines", []))
    updates_map = {u.id: u for u in payload.redline_updates}

    merged_redlines = []
    for item in current_redlines:
        upd = updates_map.get(item["id"])
        if upd:
            updated_item = dict(item)
            updated_item["status"] = upd.status
            if upd.suggested_text is not None:
                updated_item["suggested_text"] = upd.suggested_text
            if upd.reviewer_note is not None:
                updated_item["reviewer_note"] = upd.reviewer_note
            merged_redlines.append(updated_item)
        else:
            merged_redlines.append(item)

    decision = "revise" if payload.decision == "revise" else "approve"

    audit_graph.update_state(
        config,
        {
            "redlines": merged_redlines,
            "human_decision": decision,
            "human_feedback": payload.feedback,
        },
    )

    # Resume graph execution from checkpoint
    audit_graph.invoke(None, config=config)
    return _serialize_snapshot(thread_id)


@router.get("/audit/{thread_id}/export")
async def export_audit_report(thread_id: str, format: str = "json"):
    state_data = _serialize_snapshot(thread_id)
    report = state_data.get("final_report")
    if not report:
        raise HTTPException(
            status_code=400,
            detail="Final report is not ready yet. Complete Human-in-the-Loop approval first.",
        )

    if format.lower() == "md":
        lines = [
            f"# LexAudit Final Contract Audit Report",
            f"- **File**: {report['filename']}",
            f"- **Contract Type**: {report['contract_type']}",
            f"- **Ruleset**: {report['ruleset_name']} (`{report['ruleset_id']}`)",
            f"- **Compliance Score**: {report['compliance_score']}/100",
            f"- **Generated At**: {report['generated_at']}",
            "",
            "## Findings & Approved Redlines",
            "",
        ]
        for idx, r in enumerate(report["redlines"], 1):
            lines.extend(
                [
                    f"### {idx}. {r['title']} ({r['severity'].upper()}) — `{r['status']}`",
                    f"**Clause**: {r['clause_title']}",
                    "",
                    f"**Issue**: {r['description']}",
                    "",
                    f"**Original**:",
                    f"> {r['original_text']}",
                    "",
                    f"**Suggested Redline**:",
                    f"> {r['suggested_text']}",
                    "",
                ]
            )
        return PlainTextResponse("\n".join(lines), media_type="text/markdown")

    return report
