"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { cn, formatCost, formatDuration, formatTokens } from "@/lib/utils";
import type { SpanDTO } from "@/types/api";
import { SpanDetails } from "./span-card";

interface TraceTimelineProps {
  spans: SpanDTO[];
}

export function TraceTimeline({ spans }: TraceTimelineProps) {
  const [openId, setOpenId] = useState<string | null>(null);

  if (spans.length === 0) {
    return <p className="py-10 text-center text-sm text-ink-muted">No spans recorded</p>;
  }

  const startMs = Math.min(...spans.map((s) => new Date(s.started_at).getTime()));
  const endMs = Math.max(...spans.map((s) => new Date(s.started_at).getTime() + s.duration_ms));
  const totalMs = Math.max(1, endMs - startMs);

  return (
    <ol className="flex flex-col">
      {spans.map((span) => {
        const offset = ((new Date(span.started_at).getTime() - startMs) / totalMs) * 100;
        const width = Math.max(0.6, (span.duration_ms / totalMs) * 100);
        const isError = span.status === "error";
        const open = openId === span.id;
        return (
          <li key={span.id} className="border-t border-track first:border-0">
              <button
                type="button"
                onClick={() => setOpenId(open ? null : span.id)}
                aria-expanded={open}
                className="grid w-full grid-cols-[150px_minmax(0,1fr)_90px] items-center gap-3.5 rounded-lg px-2 py-2.5 text-left transition-colors hover:bg-surface-muted max-sm:grid-cols-[100px_minmax(0,1fr)_64px]"
              >
                <span className="flex min-w-0 items-center gap-1.5">
                  <span className="truncate font-mono text-[13px] text-ink" title={span.node_name}>
                    {span.node_name}
                  </span>
                  {isError && <Badge variant="error">error</Badge>}
                </span>
                <span className="relative h-[22px] rounded-md bg-bg">
                  <span
                    className={cn("absolute inset-y-0 rounded", isError ? "bg-critical-fg" : "bg-accent")}
                    style={{ left: `${offset}%`, width: `${width}%` }}
                  />
                </span>
                <span className="text-right font-mono text-[13px] text-ink-2">{formatDuration(span.duration_ms)}</span>
              </button>
              {open && (
                <div className="mb-3 ml-2 flex flex-col gap-3 rounded-xl border border-track p-4">
                  <div className="flex flex-wrap gap-x-5 gap-y-1 font-mono text-xs text-ink-2">
                    <span>in {formatTokens(span.input_tokens)}</span>
                    <span>out {formatTokens(span.output_tokens)}</span>
                    <span>{formatCost(span.cost_usd)}</span>
                  </div>
                  <SpanDetails span={span} />
                </div>
              )}
          </li>
        );
      })}
    </ol>
  );
}
