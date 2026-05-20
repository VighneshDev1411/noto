"use client";

import { useState } from "react";
import { formatCost, formatDuration, formatTokens } from "@/lib/utils";
import type { SpanDTO } from "@/types/api";

const NODE_COLORS: Record<string, string> = {
  rag: "border-blue-500/40 bg-blue-500/5 text-blue-300",
  planner: "border-violet-500/40 bg-violet-500/5 text-violet-300",
  security_specialist: "border-indigo-500/40 bg-indigo-500/5 text-indigo-300",
  bug_specialist: "border-indigo-500/40 bg-indigo-500/5 text-indigo-300",
  style_specialist: "border-indigo-500/40 bg-indigo-500/5 text-indigo-300",
  performance_specialist: "border-indigo-500/40 bg-indigo-500/5 text-indigo-300",
  synthesizer: "border-teal-500/40 bg-teal-500/5 text-teal-300",
  judge: "border-amber-500/40 bg-amber-500/5 text-amber-300",
};

export function nodeColor(node: string, status: string): string {
  if (status === "error") return "border-red-500/40 bg-red-500/5 text-red-300";
  return NODE_COLORS[node] ?? "border-slate-700 bg-slate-900/40 text-slate-300";
}

interface SpanCardProps {
  span: SpanDTO;
}

export function SpanCard({ span }: SpanCardProps) {
  const [open, setOpen] = useState(false);
  const colorClass = nodeColor(span.node_name, span.status);
  const inputPreview = (span.input_payload?.preview as string | undefined) ?? "";
  const outputPreview = (span.output_payload?.preview as string | undefined) ?? "";

  return (
    <div className={`rounded-lg border ${colorClass.split(" ").slice(0, 2).join(" ")} bg-slate-900/40`}>
      <button
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between gap-4 px-4 py-3 text-left transition hover:bg-slate-900/60"
      >
        <div className="flex items-center gap-3">
          <span className={`rounded-md border px-2 py-0.5 font-mono text-[11px] ${colorClass}`}>
            {span.node_name}
          </span>
          {span.status === "error" && (
            <span className="text-[11px] text-red-400">error</span>
          )}
        </div>
        <div className="flex items-center gap-6 font-mono text-[11px] text-slate-400">
          <span>{formatDuration(span.duration_ms)}</span>
          <span>in {formatTokens(span.input_tokens)} / out {formatTokens(span.output_tokens)}</span>
          <span>{formatCost(span.cost_usd)}</span>
          <span className="text-slate-600">{open ? "▴" : "▾"}</span>
        </div>
      </button>
      {open && (
        <div className="border-t border-slate-800 px-4 py-3 space-y-3">
          {span.error_message && (
            <div className="rounded-md border border-red-500/40 bg-red-500/5 px-3 py-2 text-[12px] text-red-300">
              {span.error_message}
            </div>
          )}
          {inputPreview && (
            <div>
              <p className="mb-1 text-[10px] font-medium uppercase tracking-[0.08em] text-slate-500">Input</p>
              <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded-md bg-slate-950 px-3 py-2 font-mono text-[11px] leading-relaxed text-slate-300">
                {inputPreview}
              </pre>
            </div>
          )}
          {outputPreview && (
            <div>
              <p className="mb-1 text-[10px] font-medium uppercase tracking-[0.08em] text-slate-500">Output</p>
              <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded-md bg-slate-950 px-3 py-2 font-mono text-[11px] leading-relaxed text-slate-300">
                {outputPreview}
              </pre>
            </div>
          )}
          {span.attributes && Object.keys(span.attributes).length > 0 && (
            <div>
              <p className="mb-1 text-[10px] font-medium uppercase tracking-[0.08em] text-slate-500">Attributes</p>
              <pre className="overflow-auto rounded-md bg-slate-950 px-3 py-2 font-mono text-[11px] leading-relaxed text-slate-400">
                {JSON.stringify(span.attributes, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
