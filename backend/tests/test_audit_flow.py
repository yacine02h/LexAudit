from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_rulesets():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    rs = client.get("/api/rulesets")
    assert rs.status_code == 200
    ids = {r["id"] for r in rs.json()["rulesets"]}
    assert "general_nda" in ids
    assert "dz_labor_law" in ids


def test_dz_labor_law_hitl_revise_and_approve_flow():
    sample_contract = """
    Article 1: Nature of Contract
    This is a fixed-term contract (CDD) for general administrative tasks.

    Article 2: Probationary Period
    The employee shall undergo a probationary period of 12 months.

    Article 3: Working Hours & Compensation
    The employee agrees to work 48 hours per week with no overtime pay.
    """

    upload_res = client.post(
        "/api/audit/upload",
        data={
            "raw_text": sample_contract,
            "filename": "dz_employment.txt",
            "ruleset_id": "dz_labor_law",
        },
    )
    assert upload_res.status_code == 200
    thread_id = upload_res.json()["thread_id"]

    # Stream SSE until HITL checkpoint
    with client.stream("GET", f"/api/audit/{thread_id}/stream") as stream_res:
        assert stream_res.status_code == 200
        body = "".join(stream_res.iter_text())
        assert "event: node_update" in body
        assert "event: hitl_required" in body

    state_res = client.get(f"/api/audit/{thread_id}/state")
    assert state_res.status_code == 200
    state = state_res.json()
    assert state["status"] == "awaiting_review"
    assert state["ruleset_id"] == "dz_labor_law"
    assert len(state["redlines"]) >= 3

    # Test HITL revise loop
    revise_res = client.post(
        f"/api/audit/{thread_id}/review",
        json={
            "decision": "revise",
            "feedback": "Reference Law 90-11 explicitly in French/Arabic.",
            "redline_updates": [],
        },
    )
    assert revise_res.status_code == 200
    revised_state = revise_res.json()
    assert revised_state["status"] == "awaiting_review"

    # Approve first redline, reject second, then finalize
    updates = [
        {"id": revised_state["redlines"][0]["id"], "status": "approved"},
        {"id": revised_state["redlines"][1]["id"], "status": "rejected"},
    ]
    approve_res = client.post(
        f"/api/audit/{thread_id}/review",
        json={"decision": "approve", "redline_updates": updates},
    )
    assert approve_res.status_code == 200
    final_state = approve_res.json()
    assert final_state["status"] == "completed"
    assert final_state["final_report"] is not None
    assert final_state["final_report"]["summary"]["approved_redlines"] == 1
    assert final_state["final_report"]["summary"]["rejected_redlines"] == 1

    # Export Markdown report
    md_res = client.get(f"/api/audit/{thread_id}/export?format=md")
    assert md_res.status_code == 200
    assert "# LexAudit Final Contract Audit Report" in md_res.text
