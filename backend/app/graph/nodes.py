import json
import os
from pathlib import Path
from typing import Any, Dict, List
from datetime import datetime, timezone

from app.graph.state import AuditState, RedlineItem, RiskFinding
from app.services.parser import split_into_clauses

RULESETS_DIR = Path(__file__).resolve().parent.parent / "rulesets"


def list_rulesets() -> List[Dict[str, Any]]:
    """Return metadata for all available JSON rulesets."""
    items: List[Dict[str, Any]] = []
    if not RULESETS_DIR.exists():
        return items
    for file_path in sorted(RULESETS_DIR.glob("*.json")):
        with file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        items.append(
            {
                "id": data.get("id", file_path.stem),
                "name": data.get("name", file_path.stem),
                "name_ar": data.get("name_ar", data.get("name", file_path.stem)),
                "jurisdiction": data.get("jurisdiction", "General"),
                "description": data.get("description", ""),
                "rules_count": len(data.get("rules", [])),
                "required_clauses_count": len(data.get("required_clauses", [])),
            }
        )
    return items


def load_ruleset(ruleset_id: str) -> Dict[str, Any]:
    """Load a ruleset JSON by id, falling back to general_nda."""
    candidate = RULESETS_DIR / f"{ruleset_id}.json"
    if not candidate.exists():
        candidate = RULESETS_DIR / "general_nda.json"
    with candidate.open("r", encoding="utf-8") as f:
        return json.load(f)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _llm_refine_redline(
    original_text: str,
    rule_description: str,
    fallback_redline: str,
    human_feedback: str | None = None,
) -> str:
    """Optionally use an OpenAI-compatible LLM when OPENAI_API_KEY is configured."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        if human_feedback:
            return f"{fallback_redline}\n\n[Revised per reviewer note: {human_feedback}]"
        return fallback_redline

    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            api_key=api_key,
            base_url=os.getenv("OPENAI_BASE_URL") or None,
            temperature=0.2,
            timeout=15,
        )
        prompt = (
            "You are a senior legal contract auditor. Rewrite the following contract clause "
            "to resolve the identified compliance risk while keeping the original language (English or Arabic).\n\n"
            f"Risk: {rule_description}\n"
            f"Original Clause:\n{original_text}\n\n"
        )
        if human_feedback:
            prompt += f"Reviewer Feedback to incorporate: {human_feedback}\n\n"
        prompt += "Return ONLY the revised clause text."
        response = llm.invoke(prompt)
        content = getattr(response, "content", "").strip()
        return content or fallback_redline
    except Exception:
        if human_feedback:
            return f"{fallback_redline}\n\n[Revised per reviewer note: {human_feedback}]"
        return fallback_redline


def ingest_split_node(state: AuditState) -> Dict[str, Any]:
    """Node 1: Parse and split contract text into structured clauses."""
    raw_text = state.get("raw_text", "")
    clauses = split_into_clauses(raw_text)
    return {
        "clauses": clauses,
        "events": [
            {
                "node": "ingest_split",
                "label": "Ingest & Clause Splitter",
                "status": "completed",
                "detail": f"Extracted {len(clauses)} clauses from {state.get('filename', 'contract')}.",
                "timestamp": _now_iso(),
            }
        ],
    }


def classifier_node(state: AuditState) -> Dict[str, Any]:
    """Node 2: Classify contract type and bind the target ruleset."""
    raw_lower = state.get("raw_text", "").lower()
    requested_ruleset = state.get("ruleset_id") or ""

    if not requested_ruleset:
        if any(kw in raw_lower for kw in ["cnas", "snmg", "90-11", "عمل", "أجر", "فترة تجربة", "employment"]):
            requested_ruleset = "dz_labor_law"
        else:
            requested_ruleset = "general_nda"

    ruleset = load_ruleset(requested_ruleset)
    contract_type = (
        "Algerian Labor Contract (90-11)"
        if ruleset["id"] == "dz_labor_law"
        else "Non-Disclosure / Commercial Agreement"
    )

    return {
        "ruleset_id": ruleset["id"],
        "ruleset_name": ruleset.get("name", ruleset["id"]),
        "contract_type": contract_type,
        "events": [
            {
                "node": "classifier",
                "label": "Contract Classifier",
                "status": "completed",
                "detail": f"Classified as '{contract_type}' using ruleset '{ruleset['id']}'.",
                "timestamp": _now_iso(),
            }
        ],
    }


def _scan_category_rules(
    state: AuditState, category: str
) -> List[RiskFinding]:
    """Match clauses against rules of a specific category in the active ruleset."""
    ruleset = load_ruleset(state.get("ruleset_id", "general_nda"))
    rules = [r for r in ruleset.get("rules", []) if r.get("category") == category]
    clauses = state.get("clauses", [])
    findings: List[RiskFinding] = []

    for clause in clauses:
        clause_lower = clause["text"].lower()
        for rule in rules:
            keywords = [kw.lower() for kw in rule.get("keywords", [])]
            if any(kw in clause_lower for kw in keywords):
                findings.append(
                    {
                        "id": f"{rule['id']}-{clause['id']}",
                        "clause_id": clause["id"],
                        "clause_title": clause["title"],
                        "category": category,  # type: ignore[typeddict-item]
                        "severity": rule.get("severity", "medium"),
                        "title": rule.get("title", rule["id"]),
                        "title_ar": rule.get("title_ar", rule.get("title", rule["id"])),
                        "description": rule.get("description", ""),
                        "rule_id": rule["id"],
                        "original_text": clause["text"],
                        "suggested_redline": rule.get("suggested_redline", ""),
                    }
                )
    return findings


def legal_risk_node(state: AuditState) -> Dict[str, Any]:
    """Node 3a (Parallel): Check clauses for legal & compliance risks."""
    findings = _scan_category_rules(state, "legal_risk")
    return {
        "legal_risks": findings,
        "events": [
            {
                "node": "legal_risk",
                "label": "Legal Risk Analyzer",
                "status": "completed",
                "detail": f"Identified {len(findings)} legal risk(s).",
                "timestamp": _now_iso(),
            }
        ],
    }


def financial_terms_node(state: AuditState) -> Dict[str, Any]:
    """Node 3b (Parallel): Check clauses for financial, penalty, and wage terms."""
    findings = _scan_category_rules(state, "financial_terms")
    return {
        "financial_risks": findings,
        "events": [
            {
                "node": "financial_terms",
                "label": "Financial Terms Analyzer",
                "status": "completed",
                "detail": f"Identified {len(findings)} financial/penalty finding(s).",
                "timestamp": _now_iso(),
            }
        ],
    }


def missing_clauses_node(state: AuditState) -> Dict[str, Any]:
    """Node 3c (Parallel): Detect mandatory statutory or policy clauses missing from contract."""
    ruleset = load_ruleset(state.get("ruleset_id", "general_nda"))
    raw_lower = state.get("raw_text", "").lower()
    findings: List[RiskFinding] = []

    for req in ruleset.get("required_clauses", []):
        keywords = [kw.lower() for kw in req.get("keywords", [])]
        if not any(kw in raw_lower for kw in keywords):
            findings.append(
                {
                    "id": f"MISS-{req['id']}",
                    "clause_id": "missing",
                    "clause_title": f"Missing: {req.get('title', req['id'])}",
                    "category": "missing_clause",
                    "severity": req.get("severity", "medium"),
                    "title": req.get("title", req["id"]),
                    "title_ar": req.get("title_ar", req.get("title", req["id"])),
                    "description": f"Required clause '{req.get('title')}' was not detected in the contract.",
                    "rule_id": req["id"],
                    "original_text": "[Clause absent from uploaded contract]",
                    "suggested_redline": req.get("suggested_clause", ""),
                }
            )

    return {
        "missing_clauses": findings,
        "events": [
            {
                "node": "missing_clauses",
                "label": "Missing Clauses Detector",
                "status": "completed",
                "detail": f"Detected {len(findings)} missing mandatory clause(s).",
                "timestamp": _now_iso(),
            }
        ],
    }


def redline_generator_node(state: AuditState) -> Dict[str, Any]:
    """Node 4: Aggregate parallel findings and generate side-by-side redline proposals."""
    all_findings: List[RiskFinding] = (
        list(state.get("legal_risks", []))
        + list(state.get("financial_risks", []))
        + list(state.get("missing_clauses", []))
    )
    human_feedback = state.get("human_feedback")
    existing_by_id = {r["id"]: r for r in state.get("redlines", [])}

    redlines: List[RedlineItem] = []
    for idx, f in enumerate(all_findings):
        rid = f"redline-{idx + 1}-{f['id']}"
        prev = existing_by_id.get(rid)
        if prev and prev.get("status") in ("approved", "rejected", "edited") and not human_feedback:
            redlines.append(prev)
            continue

        suggested = _llm_refine_redline(
            original_text=f["original_text"],
            rule_description=f["description"],
            fallback_redline=f["suggested_redline"],
            human_feedback=human_feedback,
        )
        redlines.append(
            {
                "id": rid,
                "finding_id": f["id"],
                "clause_id": f["clause_id"],
                "clause_title": f["clause_title"],
                "category": f["category"],
                "severity": f["severity"],
                "title": f["title"],
                "title_ar": f["title_ar"],
                "description": f["description"],
                "original_text": f["original_text"],
                "suggested_text": suggested,
                "status": prev["status"] if prev else "pending",
                "reviewer_note": prev.get("reviewer_note", "") if prev else "",
            }
        )

    return {
        "redlines": redlines,
        "human_decision": None,
        "human_feedback": None,
        "events": [
            {
                "node": "redline_generator",
                "label": "Redline & Suggestion Generator",
                "status": "completed",
                "detail": f"Generated {len(redlines)} redline proposal(s). Waiting for Human-in-the-Loop review.",
                "timestamp": _now_iso(),
            }
        ],
    }


def human_review_node(state: AuditState) -> Dict[str, Any]:
    """Node 5: Human-in-the-Loop checkpoint gate."""
    decision = state.get("human_decision") or "approve"
    return {
        "human_decision": decision,
        "events": [
            {
                "node": "human_review",
                "label": "Human-in-the-Loop Review",
                "status": "completed",
                "detail": f"Reviewer decision: {decision}.",
                "timestamp": _now_iso(),
            }
        ],
    }


def export_report_node(state: AuditState) -> Dict[str, Any]:
    """Node 6: Compile the final approved audit report."""
    redlines = state.get("redlines", [])
    approved = [r for r in redlines if r["status"] in ("approved", "edited")]
    rejected = [r for r in redlines if r["status"] == "rejected"]
    pending = [r for r in redlines if r["status"] == "pending"]

    high_count = sum(1 for r in redlines if r["severity"] == "high")
    medium_count = sum(1 for r in redlines if r["severity"] == "medium")
    low_count = sum(1 for r in redlines if r["severity"] == "low")
    risk_score = max(0, 100 - (high_count * 20 + medium_count * 10 + low_count * 5))

    report = {
        "thread_id": state.get("thread_id"),
        "filename": state.get("filename"),
        "contract_type": state.get("contract_type"),
        "ruleset_id": state.get("ruleset_id"),
        "ruleset_name": state.get("ruleset_name"),
        "generated_at": _now_iso(),
        "total_clauses": len(state.get("clauses", [])),
        "total_findings": len(redlines),
        "compliance_score": risk_score,
        "summary": {
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
            "approved_redlines": len(approved),
            "rejected_redlines": len(rejected),
            "pending_redlines": len(pending),
        },
        "redlines": redlines,
    }

    return {
        "final_report": report,
        "events": [
            {
                "node": "export_report",
                "label": "Final Audit Report Export",
                "status": "completed",
                "detail": f"Audit finalized. Compliance score: {risk_score}/100.",
                "timestamp": _now_iso(),
            }
        ],
    }
