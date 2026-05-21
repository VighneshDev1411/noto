"use client";

import Link from "next/link";
import { Dialog } from "@/components/ui/dialog";
import { formatCost, formatDuration } from "@/lib/utils";
import type { FindingChange, ReplayResponse } from "@/types/api";

interface ReplayDiffProps {
  open: boolean;
  onClose: () => void;
  result: ReplayResponse;
}

const STATUS_STYLES: Record<FindingChange["status"], { bg: string; text: string; label: string }> = {
  added:   { bg: "bg-emerald-500/10 border-emerald-500/20", text: "text-emerald-400", label: "Added" },
  dropped: { bg: "bg-red-500/10 border-red-500/20",         text: "text-red-400",     label: "Dropped" },
  kept:    { bg: "bg-slate-800/60 border-slate-700/40",     text: "text-slate-500",   label: "Kept" },
};

const SEV_COLORS: Record<string, string> = {
  critical:   "text-red-400",
  high:       "text-orange-400",
  medium:     "text-yellow-400",
  low:        "text-slate-400",
  suggestion: "text-slate-500",
};

function FindingRow({ change }: { change: FindingChange }) {
  const style = STATUS_STYLES[change.status];
  return (
    <div className={`rounded-md border px-3 py-2 ${style.bg}`}>
      <div className="flex items-center gap-2">
        <span className={`text-[10px] font-semibold uppercase tracking-wide ${style.text}`}>
          {style.label}
        </span>
        <span className={`text-[10px] font-medium uppercase ${SEV_COLORS[change.severity] ?? "text-slate-400"}`}>
          {change.severity}
        </span>
        <span className="font-mono text-[10px] text-slate-500">
          {change.file_path}:{change.line_number}
        </span>
        <span className="text-[10px] text-slate-600">({change.category})</span>
      </div>
      <p className="mt-1 text-[11px] leading-relaxed text-slate-400 line-clamp-2">{change.body}</p>
    </div>
  );
}

export function ReplayDiff({ open, onClose, result }: ReplayDiffProps) {
  const added = result.changes.filter((c) => c.status === "added");
  const dropped = result.changes.filter((c) => c.status === "dropped");
  const kept = result.changes.filter((c) => c.status === "kept");

  return (
    <Dialog open={open} onClose={onClose} title="Replay Diff" className="max-w-2xl">
      <div className="space-y-4">
        <div className="flex flex-wrap gap-4 rounded-lg border border-slate-800 bg-slate-900/60 px-4 py-3">
          <div className="text-center">
            <p className="text-[10px] uppercase tracking-wide text-slate-600">Kept</p>
            <p className="font-mono text-[15px] font-semibold text-slate-300">{result.kept}</p>
          </div>
          <div className="text-center">
            <p className="text-[10px] uppercase tracking-wide text-slate-600">Added</p>
            <p className="font-mono text-[15px] font-semibold text-emerald-400">{result.added}</p>
          </div>
          <div className="text-center">
            <p className="text-[10px] uppercase tracking-wide text-slate-600">Dropped</p>
            <p className="font-mono text-[15px] font-semibold text-red-400">{result.dropped}</p>
          </div>
          <div className="text-center">
            <p className="text-[10px] uppercase tracking-wide text-slate-600">Cost</p>
            <p className="font-mono text-[13px] text-slate-300">{formatCost(result.cost_usd)}</p>
          </div>
          <div className="text-center">
            <p className="text-[10px] uppercase tracking-wide text-slate-600">Duration</p>
            <p className="font-mono text-[13px] text-slate-300">{formatDuration(result.duration_ms)}</p>
          </div>
        </div>

        <div className="max-h-[50vh] space-y-2 overflow-y-auto pr-1">
          {added.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[10px] font-semibold uppercase tracking-wide text-emerald-500">
                New findings ({added.length})
              </p>
              {added.map((c, i) => <FindingRow key={i} change={c} />)}
            </div>
          )}
          {dropped.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[10px] font-semibold uppercase tracking-wide text-red-500">
                No longer flagged ({dropped.length})
              </p>
              {dropped.map((c, i) => <FindingRow key={i} change={c} />)}
            </div>
          )}
          {kept.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-600">
                Unchanged ({kept.length})
              </p>
              {kept.map((c, i) => <FindingRow key={i} change={c} />)}
            </div>
          )}
        </div>

        <div className="flex justify-end border-t border-slate-800 pt-3">
          <Link
            href={`/dashboard/reviews/${result.replay_review_id}`}
            onClick={onClose}
            className="text-[12px] text-indigo-400 hover:text-indigo-300 hover:underline"
          >
            View full replay review →
          </Link>
        </div>
      </div>
    </Dialog>
  );
}
