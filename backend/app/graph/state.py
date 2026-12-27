from typing import Annotated, Any, Dict, List, Literal, Optional, TypedDict
import operator


class ClauseItem(TypedDict):
    id: str
    title: str
    text: str


class RiskFinding(TypedDict):
    id: str
    clause_id: str
    clause_title: str
    category: Literal["legal_risk", "financial_terms", "missing_clause"]
    severity: Literal["high", "medium", "low"]
    title: str
    title_ar: str
    description: str
    rule_id: str
    original_text: str
    suggested_redline: str


class RedlineItem(TypedDict):
    id: str
    finding_id: str
    clause_id: str
    clause_title: str
    category: Literal["legal_risk", "financial_terms", "missing_clause"]
    severity: Literal["high", "medium", "low"]
    title: str
    title_ar: str
    description: str
    original_text: str
    suggested_text: str
    status: Literal["pending", "approved", "rejected", "edited"]
    reviewer_note: str


class AuditState(TypedDict, total=False):
    thread_id: str
    filename: str
    raw_text: str
    ruleset_id: str
    ruleset_name: str
    contract_type: str
    clauses: List[ClauseItem]
    legal_risks: List[RiskFinding]
    financial_risks: List[RiskFinding]
    missing_clauses: List[RiskFinding]
    redlines: List[RedlineItem]
    human_decision: Optional[Literal["approve", "revise"]]
    human_feedback: Optional[str]
    final_report: Optional[Dict[str, Any]]
    events: Annotated[List[Dict[str, Any]], operator.add]
