import React, { useState } from "react";
import { Check, Edit3, X, AlertTriangle } from "lucide-react";
import type { RedlineItem } from "../types/audit";

interface ClauseDiffProps {
  redlines: RedlineItem[];
  isEditable: boolean;
  onUpdateRedline: (
    id: string,
    patch: Partial<Pick<RedlineItem, "status" | "suggested_text" | "reviewer_note">>
  ) => void;
}

const SEVERITY_BADGE: Record<string, string> = {
  high: "border-rose-500/40 bg-rose-500/15 text-rose-300",
  medium: "border-amber-500/40 bg-amber-500/15 text-amber-300",
  low: "border-sky-500/40 bg-sky-500/15 text-sky-300",
};

const CATEGORY_LABEL: Record<string, string> = {
  legal_risk: "Legal Risk",
  financial_terms: "Financial Terms",
  missing_clause: "Missing Clause",
};

export const ClauseDiff: React.FC<ClauseDiffProps> = ({
  redlines,
  isEditable,
  onUpdateRedline,
}) => {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftText, setDraftText] = useState<string>("");

  if (redlines.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-8 text-center text-sm text-slate-400">
        No compliance risks or missing clauses detected for this ruleset.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {redlines.map((item) => {
        const isEditing = editingId === item.id;

        return (
          <div
            key={item.id}
            className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 shadow-lg"
          >
            <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="mb-1 flex flex-wrap items-center gap-2">
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                      SEVERITY_BADGE[item.severity] || SEVERITY_BADGE.medium
                    }`}
                  >
                    {item.severity}
                  </span>
                  <span className="rounded-full border border-slate-700 bg-slate-800 px-2.5 py-0.5 text-[11px] text-slate-300">
                    {CATEGORY_LABEL[item.category] || item.category}
                  </span>
                  <span className="text-xs text-slate-400">
                    {item.clause_title}
                  </span>
                </div>
                <h4 className="flex items-center gap-2 text-base font-semibold text-white">
                  <AlertTriangle className="h-4 w-4 text-amber-400" />
                  {item.title}
                </h4>
                {item.title_ar && item.title_ar !== item.title && (
                  <p className="text-xs text-slate-400" dir="rtl">
                    {item.title_ar}
                  </p>
                )}
                <p className="mt-1 text-xs text-slate-300">
                  {item.description}
                </p>
              </div>

              <div className="flex items-center gap-2">
                <span
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold uppercase ${
                    item.status === "approved" || item.status === "edited"
                      ? "bg-emerald-500/20 text-emerald-300"
                      : item.status === "rejected"
                      ? "bg-rose-500/20 text-rose-300"
                      : "bg-slate-800 text-slate-300"
                  }`}
                >
                  {item.status}
                </span>

                {isEditable && (
                  <>
                    <button
                      type="button"
                      onClick={() =>
                        onUpdateRedline(item.id, { status: "approved" })
                      }
                      title="Approve Redline"
                      className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1 text-xs font-medium text-emerald-300 hover:bg-emerald-500/25"
                    >
                      <Check className="h-3.5 w-3.5" />
                      Approve
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        onUpdateRedline(item.id, { status: "rejected" })
                      }
                      title="Reject Redline"
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-500/40 bg-rose-500/15 px-2.5 py-1 text-xs font-medium text-rose-300 hover:bg-rose-500/25"
                    >
                      <X className="h-3.5 w-3.5" />
                      Reject
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        if (isEditing) {
                          onUpdateRedline(item.id, {
                            status: "edited",
                            suggested_text: draftText,
                          });
                          setEditingId(null);
                        } else {
                          setDraftText(item.suggested_text);
                          setEditingId(item.id);
                        }
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-sky-500/40 bg-sky-500/15 px-2.5 py-1 text-xs font-medium text-sky-300 hover:bg-sky-500/25"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      {isEditing ? "Save Edit" : "Edit"}
                    </button>
                  </>
                )}
              </div>
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-xl border border-rose-500/25 bg-rose-950/20 p-3.5">
                <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-rose-300">
                  Original Clause
                </div>
                <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-200">
                  {item.original_text}
                </pre>
              </div>

              <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/20 p-3.5">
                <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
                  Suggested Redline
                </div>
                {isEditing ? (
                  <textarea
                    value={draftText}
                    onChange={(e) => setDraftText(e.target.value)}
                    rows={4}
                    className="w-full rounded-lg border border-emerald-500/40 bg-slate-950 p-2 text-xs text-slate-100 focus:outline-none"
                  />
                ) : (
                  <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-emerald-100">
                    {item.suggested_text}
                  </pre>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};
