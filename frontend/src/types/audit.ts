export interface RulesetMeta {
  id: string;
  name: string;
  name_ar: string;
  jurisdiction: string;
  description: string;
  rules_count: number;
  required_clauses_count: number;
}

export interface ClauseItem {
  id: string;
  title: string;
  text: string;
}

export interface AgentEvent {
  node: string;
  label: string;
  status: string;
  detail: string;
  timestamp: string;
}

export interface RedlineItem {
  id: string;
  finding_id: string;
  clause_id: string;
  clause_title: string;
  category: "legal_risk" | "financial_terms" | "missing_clause";
  severity: "high" | "medium" | "low";
  title: string;
  title_ar: string;
  description: string;
  original_text: string;
  suggested_text: string;
  status: "pending" | "approved" | "rejected" | "edited";
  reviewer_note: string;
}

export interface FinalReport {
  thread_id: string;
  filename: string;
  contract_type: string;
  ruleset_id: string;
  ruleset_name: string;
  generated_at: string;
  total_clauses: number;
  total_findings: number;
  compliance_score: number;
  summary: {
    high: number;
    medium: number;
    low: number;
    approved_redlines: number;
    rejected_redlines: number;
    pending_redlines: number;
  };
  redlines: RedlineItem[];
}

export interface AuditState {
  thread_id: string;
  status: "pending" | "running" | "awaiting_review" | "completed";
  next_nodes: string[];
  filename: string;
  contract_type: string;
  ruleset_id: string;
  ruleset_name: string;
  clauses: ClauseItem[];
  redlines: RedlineItem[];
  events: AgentEvent[];
  final_report: FinalReport | null;
}
