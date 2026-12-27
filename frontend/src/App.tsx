import { useEffect, useState } from "react";
import { Download, RefreshCw, Scale, CheckCircle } from "lucide-react";
import { UploadPanel } from "./components/UploadPanel";
import { AgentTrace } from "./components/AgentTrace";
import { ClauseDiff } from "./components/ClauseDiff";
import type { AuditState, RedlineItem, RulesetMeta } from "./types/audit";

const API_BASE = import.meta.env.VITE_API_BASE || "";

export function App() {
  const [rulesets, setRulesets] = useState<RulesetMeta[]>([]);
  const [auditState, setAuditState] = useState<AuditState | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/rulesets`)
      .then((r) => r.json())
      .then((data) => setRulesets(data.rulesets || []))
      .catch(() => setRulesets([]));
  }, []);

  const handleStartAudit = async (payload: {
    file?: File | null;
    rawText?: string;
    filename?: string;
    rulesetId: string;
  }) => {
    setError(null);
    setIsStreaming(true);

    try {
      const formData = new FormData();
      if (payload.file) {
        formData.append("file", payload.file);
      } else if (payload.rawText) {
        formData.append("raw_text", payload.rawText);
        formData.append("filename", payload.filename || "contract.txt");
      }
      if (payload.rulesetId) {
        formData.append("ruleset_id", payload.rulesetId);
      }

      const uploadRes = await fetch(`${API_BASE}/api/audit/upload`, {
        method: "POST",
        body: formData,
      });
      if (!uploadRes.ok) {
        const err = await uploadRes.json();
        throw new Error(err.detail || "Upload failed");
      }
      const { thread_id, filename } = await uploadRes.json();

      setAuditState({
        thread_id,
        status: "running",
        next_nodes: [],
        filename,
        contract_type: "",
        ruleset_id: payload.rulesetId,
        ruleset_name: "",
        clauses: [],
        redlines: [],
        events: [],
        final_report: null,
      });

      const es = new EventSource(`${API_BASE}/api/audit/${thread_id}/stream`);

      es.addEventListener("node_update", (ev) => {
        const parsed = JSON.parse((ev as MessageEvent).data);
        setAuditState((prev) =>
          prev
            ? {
                ...prev,
                events: [...prev.events, ...(parsed.events || [])],
              }
            : prev
        );
      });

      es.addEventListener("hitl_required", (ev) => {
        const fullState: AuditState = JSON.parse((ev as MessageEvent).data);
        setAuditState(fullState);
        setIsStreaming(false);
        es.close();
      });

      es.addEventListener("completed", (ev) => {
        const fullState: AuditState = JSON.parse((ev as MessageEvent).data);
        setAuditState(fullState);
        setIsStreaming(false);
        es.close();
      });

      es.addEventListener("error", () => {
        setIsStreaming(false);
        es.close();
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start audit");
      setIsStreaming(false);
    }
  };

  const handleUpdateRedline = (
    id: string,
    patch: Partial<Pick<RedlineItem, "status" | "suggested_text" | "reviewer_note">>
  ) => {
    setAuditState((prev) =>
      prev
        ? {
            ...prev,
            redlines: prev.redlines.map((r) =>
              r.id === id ? { ...r, ...patch } : r
            ),
          }
        : prev
    );
  };

  const submitHumanDecision = async (decision: "approve" | "revise") => {
    if (!auditState) return;
    setError(null);
    setIsStreaming(true);

    try {
      const res = await fetch(
        `${API_BASE}/api/audit/${auditState.thread_id}/review`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            decision,
            feedback: decision === "revise" ? feedback : undefined,
            redline_updates: auditState.redlines.map((r) => ({
              id: r.id,
              status: r.status,
              suggested_text: r.suggested_text,
              reviewer_note: r.reviewer_note,
            })),
          }),
        }
      );

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Review submission failed");
      }
      const nextState: AuditState = await res.json();
      setAuditState(nextState);
      if (decision === "revise") setFeedback("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit review");
    } finally {
      setIsStreaming(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800/80 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400">
              <Scale className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">
                LexAudit <span className="text-emerald-400">/ ClauseGraph</span>
              </h1>
              <p className="text-xs text-slate-400">
                Multi-Step LangGraph Contract Auditor with Parallel Policy Checks & HITL
              </p>
            </div>
          </div>
          <span className="rounded-full border border-slate-800 bg-slate-900 px-3 py-1 text-xs text-slate-400">
            LangGraph + FastAPI + React
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        <UploadPanel
          rulesets={rulesets}
          isRunning={isStreaming}
          onStartAudit={handleStartAudit}
        />

        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
            {error}
          </div>
        )}

        {auditState && (
          <>
            <AgentTrace
              events={auditState.events}
              status={auditState.status}
              contractType={auditState.contract_type}
              rulesetName={auditState.ruleset_name}
            />

            {auditState.status === "awaiting_review" && (
              <div className="flex flex-col gap-3 rounded-2xl border border-amber-500/40 bg-amber-500/10 p-5 md:flex-row md:items-center md:justify-between">
                <div>
                  <h3 className="text-sm font-semibold text-amber-200">
                    Human-in-the-Loop Checkpoint Reached
                  </h3>
                  <p className="text-xs text-amber-200/80">
                    Approve, reject, or edit individual redlines below, then finalize the audit report or request a revision.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <input
                    type="text"
                    value={feedback}
                    onChange={(e) => setFeedback(e.target.value)}
                    placeholder="Revision note (optional)..."
                    className="rounded-lg border border-amber-500/30 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none"
                  />
                  <button
                    type="button"
                    disabled={isStreaming}
                    onClick={() => submitHumanDecision("revise")}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-amber-400/50 bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-200 hover:bg-amber-500/30"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Revise Redlines
                  </button>
                  <button
                    type="button"
                    disabled={isStreaming}
                    onClick={() => submitHumanDecision("approve")}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-4 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    <CheckCircle className="h-3.5 w-3.5" />
                    Approve & Export Report
                  </button>
                </div>
              </div>
            )}

            {auditState.final_report && (
              <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-emerald-500/40 bg-emerald-500/10 p-5">
                <div>
                  <h3 className="text-base font-semibold text-emerald-200">
                    Final Audit Report Ready — Compliance Score:{" "}
                    {auditState.final_report.compliance_score}/100
                  </h3>
                  <p className="text-xs text-emerald-200/80">
                    Clauses: {auditState.final_report.total_clauses} | Findings:{" "}
                    {auditState.final_report.total_findings} | Approved:{" "}
                    {auditState.final_report.summary.approved_redlines} | Rejected:{" "}
                    {auditState.final_report.summary.rejected_redlines}
                  </p>
                </div>
                <div className="flex gap-2">
                  <a
                    href={`${API_BASE}/api/audit/${auditState.thread_id}/export?format=md`}
                    download={`${auditState.filename}_audit_report.md`}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Export Markdown
                  </a>
                  <a
                    href={`${API_BASE}/api/audit/${auditState.thread_id}/export?format=json`}
                    download={`${auditState.filename}_audit_report.json`}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-emerald-300 hover:bg-slate-800"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Export JSON
                  </a>
                </div>
              </div>
            )}

            <ClauseDiff
              redlines={auditState.redlines}
              isEditable={auditState.status === "awaiting_review"}
              onUpdateRedline={handleUpdateRedline}
            />
          </>
        )}
      </main>
    </div>
  );
}

export default App;
