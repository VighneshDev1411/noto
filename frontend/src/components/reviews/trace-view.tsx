"use client";

import { useCallback, useEffect, useState } from "react";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { LoadError } from "@/components/ui/load-error";
import { formatCost, formatDuration } from "@/lib/utils";
import type { TraceResponse } from "@/types/api";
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
    return <Skeleton className="h-72 w-full rounded-3xl" />;
  }

  if (error) {
    return <LoadError message={error} onRetry={() => void fetchTrace()} />;
  }

  if (!trace || trace.spans.length === 0) {
    return (
      <Card className="px-6 py-12 text-center text-sm text-ink-muted">
        {!trace
          ? "No trace available for this review."
          : "No spans recorded. This review predates the trace viewer, so run a new review to see its trace."}
      </Card>
    );
  }

  return (
    <Card className="flex flex-col gap-4 p-6 max-md:p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-[17px] font-medium text-ink">Agent trace</h2>
        <span className="font-mono text-xs text-ink-muted">
          {formatDuration(trace.total_duration_ms)} · {formatCost(trace.total_cost_usd)} · {trace.spans.length} spans
        </span>
      </div>
      <TraceTimeline spans={trace.spans} />
    </Card>
  );
}
