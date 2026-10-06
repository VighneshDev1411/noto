"use client";

import { useCallback, useEffect, useState } from "react";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { LoadError } from "@/components/ui/load-error";
import { formatCost, formatDuration, formatTokens } from "@/lib/utils";
import type { TraceResponse } from "@/types/api";
import { SpanCard } from "./span-card";
import { TraceTimeline } from "./trace-timeline";

interface TraceViewProps {
  reviewId: string;
}

export function TraceView({ reviewId }: TraceViewProps) {
  const [trace, setTrace] = useState<TraceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchTrace = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.get<TraceResponse>(`/reviews/${reviewId}/trace`);
      setTrace(data);
    } catch (e) {
      setError(errorMessage(e, "trace"));
    } finally {
      setLoading(false);
    }
  }, [reviewId]);

  useEffect(() => {
    void fetchTrace();
  }, [fetchTrace]);

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-20 w-full" />
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <LoadError message={error} onRetry={() => void fetchTrace()} />
    );
  }

  if (!trace) {
    return (
      <Card>
        <div className="px-5 py-10 text-center text-[13px] text-slate-500">No trace available for this review.</div>
      </Card>
    );
  }

  if (trace.spans.length === 0) {
    return (
      <Card>
        <div className="px-5 py-10 text-center text-[13px] text-slate-500">
          No spans recorded — this review predates the trace viewer. Run a new review to see its trace.
        </div>
      </Card>
    );
  }

  const stats = [
    { label: "Spans", value: String(trace.spans.length) },
    { label: "Duration", value: formatDuration(trace.total_duration_ms) },
    { label: "Cost", value: formatCost(trace.total_cost_usd) },
    { label: "Tokens In", value: formatTokens(trace.total_input_tokens) },
    { label: "Tokens Out", value: formatTokens(trace.total_output_tokens) },
  ];

  return (
    <div className="space-y-4">
      <Card>
        <div className="flex flex-wrap gap-6 px-5 py-4">
          {stats.map(({ label, value }) => (
            <div key={label}>
              <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600">{label}</p>
              <p className="mt-0.5 font-mono text-[14px] font-medium text-slate-200">{value}</p>
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <div className="px-5 py-3 border-b border-slate-800">
          <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Timeline</p>
        </div>
        <div className="px-5 py-4">
          <TraceTimeline spans={trace.spans} />
        </div>
      </Card>

      <Card>
        <div className="px-5 py-3 border-b border-slate-800">
          <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Spans</p>
        </div>
        <div className="space-y-2 p-3">
          {trace.spans.map((span) => (
            <SpanCard key={span.id} span={span} />
          ))}
        </div>
      </Card>
    </div>
  );
}
