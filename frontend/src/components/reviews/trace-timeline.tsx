"use client";

import type { SpanDTO } from "@/types/api";
import { nodeColor } from "./span-card";

interface TraceTimelineProps {
  spans: SpanDTO[];
}

export function TraceTimeline({ spans }: TraceTimelineProps) {
  if (spans.length === 0) {
    return (
      <div className="flex h-32 items-center justify-center text-[13px] text-slate-600">
        No spans recorded
      </div>
    );
  }

  const startMs = Math.min(...spans.map((s) => new Date(s.started_at).getTime()));
  const endMs = Math.max(...spans.map((s) => new Date(s.started_at).getTime() + s.duration_ms));
  const totalMs = Math.max(1, endMs - startMs);

  return (
    <div className="space-y-1.5">
      {spans.map((span) => {
        const offset = ((new Date(span.started_at).getTime() - startMs) / totalMs) * 100;
        const width = Math.max(0.5, (span.duration_ms / totalMs) * 100);
        const colorClass = nodeColor(span.node_name, span.status);
        const barClass = colorClass.split(" ").filter((c) => c.startsWith("border-") || c.startsWith("bg-")).join(" ");
        return (
          <div key={span.id} className="grid grid-cols-[160px_1fr_80px] items-center gap-3">
            <span className="truncate font-mono text-[11px] text-slate-400" title={span.node_name}>
              {span.node_name}
            </span>
            <div className="relative h-5 rounded bg-slate-900/60">
              <div
                className={`absolute h-5 rounded border ${barClass}`}
                style={{ left: `${offset}%`, width: `${width}%` }}
                title={`${span.duration_ms}ms`}
              />
            </div>
            <span className="text-right font-mono text-[11px] text-slate-500">{span.duration_ms}ms</span>
          </div>
        );
      })}
    </div>
  );
}
