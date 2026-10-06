"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { DashboardNavbar } from "@/components/layout/dashboard-navbar";
import { AutoFixButton } from "@/components/reviews/autofix-button";
import { FindingCard } from "@/components/reviews/finding-card";
import { StatusBadge } from "@/components/reviews/status-badge";
import { DiffView } from "@/components/reviews/diff-view";
import { TraceView } from "@/components/reviews/trace-view";
import { ReplayButton } from "@/components/reviews/replay-button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { LoadError } from "@/components/ui/load-error";
import { ApiError, errorMessage } from "@/lib/errors";
import { formatDate, formatCost, formatDuration, formatTokens } from "@/lib/utils";
import type { ReviewResponse } from "@/types/api";

export default function ReviewDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [review, setReview] = useState<ReviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [severityFilter, setSeverityFilter] = useState("all");
  const [tab, setTab] = useState<"findings" | "diff" | "trace">("findings");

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
    <div className="flex flex-1 flex-col overflow-hidden">
      <DashboardNavbar title="Review Detail">
        <Link href="/dashboard/reviews" className="text-xs text-slate-500 hover:text-slate-300">
          ← Back to reviews
        </Link>
      </DashboardNavbar>

      <main className="flex-1 overflow-y-auto p-6 space-y-6">
        {loadError && <LoadError message={loadError} onRetry={() => void fetchReview()} />}
        {loading ? (
          <div className="space-y-4">
            <Skeleton className="h-32 w-full" />
            <Skeleton className="h-48 w-full" />
          </div>
        ) : !review ? (
          loadError ? null : (
            <div className="flex h-64 items-center justify-center text-slate-500">Review not found</div>
          )
        ) : (
          <>
            <Card>
              <div className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-3">
                      <span className="font-mono text-[18px] font-bold text-slate-100">
                        PR #{review.pr_number}
                      </span>
                      <StatusBadge status={review.status} />
                    </div>
                    {review.summary && (
                      <p className="mt-1 text-[13px] text-slate-400 max-w-2xl leading-relaxed">{review.summary}</p>
                    )}
                    <p className="mt-1 text-[11px] text-slate-600">{formatDate(review.created_at)}</p>
                    <div className="mt-3">
                      <AutoFixButton reviewId={id} />
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-4">
                    {[
                      { label: "Cost", value: formatCost(review.cost_usd) },
                      { label: "Duration", value: formatDuration(review.duration_ms) },
                      { label: "Tokens In", value: formatTokens(review.input_tokens) },
                      { label: "Tokens Out", value: formatTokens(review.output_tokens) },
                      { label: "Findings", value: String(review.comments.length) },
                      ...(review.filtered_finding_count != null && review.filtered_finding_count > 0
                        ? [{ label: "Filtered by Judge", value: String(review.filtered_finding_count), accent: true }]
                        : []),
                    ].map(({ label, value, accent }) => (
                      <div key={label} className="text-right">
                        <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600">{label}</p>
                        <p className={`mt-0.5 font-mono text-[13px] font-medium ${accent ? "text-amber-400" : "text-slate-200"}`}>
                          {value}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </Card>

            <div className="flex gap-1 rounded-lg bg-slate-900/60 border border-slate-800 p-1 w-fit">
              <button
                onClick={() => setTab("findings")}
                className={`rounded-md px-4 py-1.5 text-[13px] font-medium transition-colors ${
                  tab === "findings"
                    ? "bg-slate-800 text-slate-100"
                    : "text-slate-500 hover:text-slate-300"
                }`}
              >
                Findings ({review.comments.length})
              </button>
              <button
                onClick={() => setTab("diff")}
                className={`rounded-md px-4 py-1.5 text-[13px] font-medium transition-colors ${
                  tab === "diff"
                    ? "bg-slate-800 text-slate-100"
                    : "text-slate-500 hover:text-slate-300"
                }`}
              >
                Diff View
              </button>
              <button
                onClick={() => setTab("trace")}
                className={`rounded-md px-4 py-1.5 text-[13px] font-medium transition-colors ${
                  tab === "trace"
                    ? "bg-slate-800 text-slate-100"
                    : "text-slate-500 hover:text-slate-300"
                }`}
              >
                Trace
              </button>
            </div>

            {tab === "findings" ? (
              <Card>
                <div className="flex items-center justify-between px-5 py-3 border-b border-slate-800">
                  <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Findings</p>
                  <div className="flex gap-1">
                    {["all", "critical", "high", "medium", "low"].map((s) => (
                      <button
                        key={s}
                        onClick={() => setSeverityFilter(s)}
                        className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors capitalize ${
                          severityFilter === s
                            ? "bg-indigo-500/20 text-indigo-400 border border-indigo-500/30"
                            : "text-slate-500 hover:text-slate-300 border border-transparent"
                        }`}
                      >
                        {s === "all"
                          ? `All (${review.comments.length})`
                          : `${s} (${review.comments.filter((c) => c.severity === s).length})`}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="p-4 space-y-3">
                  {filtered.length === 0 ? (
                    <p className="py-8 text-center text-[13px] text-slate-600">
                      No findings for this filter
                    </p>
                  ) : (
                    filtered.map((finding) => (
                      <FindingCard key={finding.id} finding={finding} reviewId={id} />
                    ))
                  )}
                </div>
              </Card>
            ) : tab === "diff" ? (
              <DiffView reviewId={id} />
            ) : (
              <div className="space-y-4">
                <div className="flex justify-end">
                  <ReplayButton reviewId={id} />
                </div>
                <TraceView reviewId={id} />
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
