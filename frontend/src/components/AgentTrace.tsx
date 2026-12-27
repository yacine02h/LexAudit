import React from "react";
import { CheckCircle2, Clock, GitBranch, PauseCircle } from "lucide-react";
import type { AgentEvent } from "../types/audit";

interface AgentTraceProps {
  events: AgentEvent[];
  status: string;
  contractType?: string;
  rulesetName?: string;
}

const PIPELINE_NODES = [
  { id: "ingest_split", label: "1. Ingest & Split" },
  { id: "classifier", label: "2. Classifier" },
  { id: "legal_risk", label: "3a. Legal Risk (∥)" },
  { id: "financial_terms", label: "3b. Financial Terms (∥)" },
  { id: "missing_clauses", label: "3c. Missing Clauses (∥)" },
  { id: "redline_generator", label: "4. Redline Generator" },
  { id: "human_review", label: "5. HITL Checkpoint" },
  { id: "export_report", label: "6. Final Report" },
];

export const AgentTrace: React.FC<AgentTraceProps> = ({
  events,
  status,
  contractType,
  rulesetName,
}) => {
  const completedNodes = new Set(events.map((e) => e.node));

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-xl">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <GitBranch className="h-5 w-5 text-sky-400" />
          <h3 className="text-base font-semibold text-white">
            LangGraph Execution Trace (SSE)
          </h3>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          {contractType && (
            <span className="rounded-full border border-sky-500/30 bg-sky-500/10 px-2.5 py-0.5 text-sky-300">
              {contractType}
            </span>
          )}
          {rulesetName && (
            <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-emerald-300">
              {rulesetName}
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-8">
        {PIPELINE_NODES.map((node) => {
          const isDone = completedNodes.has(node.id);
          const isHitlWaiting =
            node.id === "human_review" && status === "awaiting_review";

          return (
            <div
              key={node.id}
              className={`flex flex-col justify-between rounded-xl border p-2.5 text-xs transition ${
                isHitlWaiting
                  ? "border-amber-400/60 bg-amber-500/15 text-amber-200"
                  : isDone
                  ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
                  : "border-slate-800 bg-slate-950/60 text-slate-500"
              }`}
            >
              <div className="mb-1 flex items-center justify-between">
                {isHitlWaiting ? (
                  <PauseCircle className="h-4 w-4 text-amber-400" />
                ) : isDone ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                ) : (
                  <Clock className="h-4 w-4 text-slate-600" />
                )}
              </div>
              <span className="font-medium leading-tight">{node.label}</span>
            </div>
          );
        })}
      </div>

      {events.length > 0 && (
        <div className="mt-4 max-h-40 space-y-1.5 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
          {events.map((ev, i) => (
            <div key={`${ev.node}-${i}`} className="flex items-start gap-2">
              <span className="shrink-0 font-mono text-emerald-400">
                [{ev.node}]
              </span>
              <span className="text-slate-300">{ev.detail}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
