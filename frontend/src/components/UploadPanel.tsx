import React, { useState } from "react";
import { FileUp, Play, Sparkles, ShieldCheck } from "lucide-react";
import type { RulesetMeta } from "../types/audit";

interface UploadPanelProps {
  rulesets: RulesetMeta[];
  isRunning: boolean;
  onStartAudit: (payload: {
    file?: File | null;
    rawText?: string;
    filename?: string;
    rulesetId: string;
  }) => void;
}

const SAMPLE_DZ_CONTRACT = `Article 1: Nature du Contrat (عقد عمل)
This is a fixed-term contract (CDD) for general software engineering duties without a specified temporary reason.

Article 2: Période d'essai / فترة التجربة
The employee shall complete a probationary period of 12 months before confirmation.

Article 3: Durée du travail & Rémunération
The employee agrees to work 48 hours per week with no overtime compensation.

Article 4: Non-Compete
The employee shall not work in any related technology field anywhere in the world for 5 years after termination.`;

const SAMPLE_NDA_CONTRACT = `Article 1: Definition of Confidential Information
Confidential Information includes all information whatsoever disclosed orally or in writing, whether marked or not.

Article 2: Term of Confidentiality
The Receiving Party's obligations of confidentiality shall continue in perpetuity and forever.

Article 3: Remedies & Liquidated Damages
In the event of any breach, the Receiving Party shall pay automatic liquidated damages and penalty of $250,000 and bear unlimited liability for all consequential damages.`;

export const UploadPanel: React.FC<UploadPanelProps> = ({
  rulesets,
  isRunning,
  onStartAudit,
}) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [rawText, setRawText] = useState<string>("");
  const [rulesetId, setRulesetId] = useState<string>("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile && !rawText.trim()) return;
    onStartAudit({
      file: selectedFile,
      rawText: selectedFile ? undefined : rawText,
      filename: selectedFile ? selectedFile.name : "pasted_contract.txt",
      rulesetId,
    });
  };

  const loadSample = (type: "dz" | "nda") => {
    setSelectedFile(null);
    if (type === "dz") {
      setRawText(SAMPLE_DZ_CONTRACT);
      setRulesetId("dz_labor_law");
    } else {
      setRawText(SAMPLE_NDA_CONTRACT);
      setRulesetId("general_nda");
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 shadow-xl backdrop-blur"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-semibold text-white">
            <ShieldCheck className="h-5 w-5 text-emerald-400" />
            Contract Ingestion & Ruleset
          </h2>
          <p className="text-xs text-slate-400">
            Upload a PDF/DOCX contract or test with a built-in compliance sample.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => loadSample("dz")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-300 hover:bg-amber-500/20"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Sample: DZ Labor Law (90-11)
          </button>
          <button
            type="button"
            onClick={() => loadSample("nda")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/30 bg-sky-500/10 px-3 py-1.5 text-xs font-medium text-sky-300 hover:bg-sky-500/20"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Sample: Corporate NDA
          </button>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <div className="md:col-span-2 space-y-3">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-700 bg-slate-950/60 p-4 text-center transition hover:border-emerald-500/50">
            <FileUp className="mb-1.5 h-6 w-6 text-slate-400" />
            <span className="text-sm font-medium text-slate-200">
              {selectedFile
                ? `Selected: ${selectedFile.name}`
                : "Click to upload PDF, DOCX, or TXT"}
            </span>
            <span className="text-xs text-slate-500">
              Or paste contract clauses below
            </span>
            <input
              type="file"
              accept=".pdf,.docx,.txt,.md"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0] || null;
                setSelectedFile(file);
              }}
            />
          </label>

          <textarea
            value={rawText}
            onChange={(e) => {
              setRawText(e.target.value);
              if (selectedFile) setSelectedFile(null);
            }}
            rows={5}
            placeholder="Paste contract text here (supports English, French, and Arabic clauses)..."
            className="w-full rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-xs text-slate-200 placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
          />
        </div>

        <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4">
          <div className="space-y-3">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400">
              Reference Ruleset
            </label>
            <select
              value={rulesetId}
              onChange={(e) => setRulesetId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
            >
              <option value="">Auto-Detect Contract Type</option>
              {rulesets.map((rs) => (
                <option key={rs.id} value={rs.id}>
                  {rs.name} ({rs.rules_count} rules)
                </option>
              ))}
            </select>

            {rulesetId && (
              <p className="text-xs leading-relaxed text-slate-400">
                {rulesets.find((r) => r.id === rulesetId)?.description}
              </p>
            )}
          </div>

          <button
            type="submit"
            disabled={isRunning || (!selectedFile && !rawText.trim())}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {isRunning ? "Running Audit Graph..." : "Run Multi-Step Audit"}
          </button>
        </div>
      </div>
    </form>
  );
};
