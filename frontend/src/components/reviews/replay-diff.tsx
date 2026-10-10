"use client";

import Link from "next/link";
import { Dialog } from "@/components/ui/dialog";
import { Badge, severityVariant, type BadgeVariant } from "@/components/ui/badge";
import { StatChip } from "@/components/ui/stat-chip";
import { Icon } from "@/components/ui/icon";
import { formatCost, formatDuration } from "@/lib/utils";
import type { FindingChange, ReplayResponse } from "@/types/api";

interface ReplayDiffProps {
  open: boolean;
  onClose: () => void;
  result: ReplayResponse;
}

const STATUS_BADGE: Record<FindingChange["status"], { variant: BadgeVariant; label: string }> = {
  added: { variant: "success", label: "Added" },
  dropped: { variant: "error", label: "Dropped" },
  kept: { variant: "default", label: "Kept" },
};

function FindingRow({ change }: { change: FindingChange }) {
  const status = STATUS_BADGE[change.status];
  return (
    <li className="flex flex-col gap-2 border-t border-track py-3.5 first:border-0">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={status.variant}>{status.label}</Badge>
        <Badge variant={severityVariant(change.severity)} className="capitalize">{change.severity}</Badge>
        <span className="break-all font-mono text-xs text-ink-2">
          {change.file_path}:{change.line_number}
        </span>
        <span className="text-xs capitalize text-ink-muted">{change.category}</span>
      </div>
      <p className="line-clamp-2 text-sm text-ink-2">{change.body}</p>
    </li>
  );
}

function Group({ title, changes }: { title: string; changes: FindingChange[] }) {
  if (changes.length === 0) return null;
  return (
    <section className="flex flex-col gap-1">
      <h3 className="font-mono text-[11px] uppercase tracking-[0.08em] text-ink-muted">
        {title} ({changes.length})
      </h3>
      <ul>
        {changes.map((c, i) => (
          <FindingRow key={i} change={c} />
        ))}
      </ul>
    </section>
  );
}

export function ReplayDiff({ open, onClose, result }: ReplayDiffProps) {
  return (
    <Dialog open={open} onClose={onClose} title="Replay diff" className="max-w-2xl">
      <div className="flex flex-col gap-5">
        <div className="grid grid-cols-[repeat(auto-fit,minmax(100px,1fr))] gap-2.5">
          <StatChip label="Kept" value={result.kept} />
          <StatChip label="Added" value={result.added} />
          <StatChip label="Dropped" value={result.dropped} />
          <StatChip label="Cost" value={formatCost(result.cost_usd)} />
          <StatChip label="Duration" value={formatDuration(result.duration_ms)} />
        </div>

        <div className="flex max-h-[50vh] flex-col gap-4 overflow-y-auto pr-1">
          <Group title="New findings" changes={result.changes.filter((c) => c.status === "added")} />
          <Group title="No longer flagged" changes={result.changes.filter((c) => c.status === "dropped")} />
          <Group title="Unchanged" changes={result.changes.filter((c) => c.status === "kept")} />
        </div>

        <div className="flex justify-end border-t border-track pt-4">
          <Link
            href={`/dashboard/reviews/${result.replay_review_id}`}
            onClick={onClose}
            className="inline-flex items-center gap-1.5 rounded text-sm font-medium text-accent hover:text-accent-hover"
          >
            View full replay review
            <Icon name="arrowRight" size={14} />
          </Link>
        </div>
      </div>
    </Dialog>
  );
}
