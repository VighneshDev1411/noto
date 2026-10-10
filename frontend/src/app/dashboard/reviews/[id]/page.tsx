"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { DashboardNavbar } from "@/components/layout/dashboard-navbar";
import { AutoFixButton } from "@/components/reviews/autofix-button";
import { FindingCard } from "@/components/reviews/finding-card";
import { StatusBadge } from "@/components/reviews/status-badge";
import { DiffView } from "@/components/reviews/diff-view";
import { TraceView } from "@/components/reviews/trace-view";
import { ReplayButton } from "@/components/reviews/replay-button";
import { Card } from "@/components/ui/card";
import { StatChip } from "@/components/ui/stat-chip";
import { SegmentedTabs } from "@/components/ui/segmented-tabs";
import { FilterPill } from "@/components/ui/filter-pill";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { LoadError } from "@/components/ui/load-error";
import { ApiError, errorMessage } from "@/lib/errors";
import { formatDate, formatCost, formatDuration, formatTokens, reviewTitle } from "@/lib/utils";
import type { ReviewResponse } from "@/types/api";

export default function ReviewDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [review, setReview] = useState<ReviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [severityFilter, setSeverityFilter] = useState("all");
  const [tab, setTab] = useState<"findings" | "diff" | "trace">("findings");
  const severities = ["all", "critical", "high", "medium", "low"];

  const fetchReview = useCallback(async () => {
    setLoadError(null);
    try {
      const data = await api.get<ReviewResponse>(`/reviews/${id}`);
      setReview(data);
    } catch (e) {
      if (!(e instanceof ApiError && e.status === 404)) setLoadError(errorMessage(e, "load"));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    void fetchReview();
  }, [fetchReview]);

  const filtered =
    !review
      ? []
      : severityFilter === "all"
      ? review.comments
      : review.comments.filter((c) => c.severity === severityFilter);

  return (
    <>
      <DashboardNavbar title="Review detail" back={{ href: "/dashboard/reviews", label: "Reviews" }}>
        {review && (
          <>
            <ReplayButton reviewId={id} />
            <AutoFixButton reviewId={id} />
          </>
        )}
      </DashboardNavbar>

      <main className="flex w-full max-w-content flex-col gap-6 px-8 pt-7 pb-12 max-md:px-4">
        {loadError && <LoadError message={loadError} onRetry={() => void fetchReview()} />}
        {loading ? (
          <>
            <Skeleton className="h-56 w-full rounded-3xl" />
            <Skeleton className="h-12 w-72 rounded-[14px]" />
            <Skeleton className="h-40 w-full" />
          </>
        ) : !review ? (
          loadError ? null : (
            <div className="flex flex-col items-center gap-1 rounded-3xl border border-line bg-surface py-16 text-center">
              <p className="font-medium text-ink">Review not found</p>
              <p className="text-sm text-ink-2">It may have been deleted, or the link is wrong.</p>
            </div>
          )
        ) : (
          <>
            <Card className="flex flex-col gap-[22px] p-7 max-md:p-5">
              <div className="flex flex-col gap-3">
                <div className="flex flex-wrap items-center gap-2.5">
                  <span className="font-mono text-[13px] text-ink-2">PR #{review.pr_number}</span>
                  <StatusBadge status={review.status} />
                  <time dateTime={review.created_at} className="ml-auto font-mono text-xs text-ink-muted">
                    {formatDate(review.created_at)}
                  </time>
                </div>
                <h2 className="text-[30px] font-medium leading-tight tracking-[-0.025em] text-ink max-md:text-2xl">
                  #{review.pr_number} · {reviewTitle(review.summary, review.pr_number)}
                </h2>
                {review.summary && (
                  <p className="max-w-[760px] whitespace-pre-line text-[15px] text-ink-2">{review.summary}</p>
                )}
              </div>
              <div className="grid grid-cols-[repeat(auto-fit,minmax(130px,1fr))] gap-3">
                <StatChip label="Cost" value={formatCost(review.cost_usd)} />
                <StatChip label="Duration" value={formatDuration(review.duration_ms)} />
                <StatChip label="Tokens in" value={formatTokens(review.input_tokens)} />
                <StatChip label="Tokens out" value={formatTokens(review.output_tokens)} />
                <StatChip label="Findings" value={review.comments.length} />
                {review.filtered_finding_count != null && review.filtered_finding_count > 0 && (
                  <StatChip label="Filtered" value={review.filtered_finding_count} />
                )}
              </div>
            </Card>

            <SegmentedTabs
              label="Review sections"
              value={tab}
              onChange={setTab}
              tabs={[
                { value: "findings", label: `Findings (${review.comments.length})` },
                { value: "diff", label: "Diff" },
                { value: "trace", label: "Trace" },
              ]}
            />

            <div role="tabpanel" aria-label={tab} className="flex flex-col gap-4">
              {tab === "findings" ? (
                <>
                  <div role="group" aria-label="Filter by severity" className="flex flex-wrap gap-2">
                    {severities.map((s) => {
                      const count = s === "all" ? review.comments.length : review.comments.filter((c) => c.severity === s).length;
                      return (
                        <FilterPill key={s} selected={severityFilter === s} onClick={() => setSeverityFilter(s)}>
                          <span className="capitalize">{s}</span> <span className="font-mono">{count}</span>
                        </FilterPill>
                      );
                    })}
                  </div>
                  {filtered.length === 0 ? (
                    <p className="rounded-2xl border border-line bg-surface py-12 text-center text-sm text-ink-muted">
                      No findings for this filter
                    </p>
                  ) : (
                    filtered.map((finding) => <FindingCard key={finding.id} finding={finding} reviewId={id} />)
                  )}
                </>
              ) : tab === "diff" ? (
                <DiffView reviewId={id} />
              ) : (
                <TraceView reviewId={id} />
              )}
            </div>
          </>
        )}
      </main>
    </>
  );
}
