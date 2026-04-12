"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { Topbar } from "@/components/layout/topbar";
import { AutoFixButton } from "@/components/reviews/autofix-button";
import { FindingCard } from "@/components/reviews/finding-card";
import { StatusBadge } from "@/components/reviews/status-badge";
import { DiffView } from "@/components/reviews/diff-view";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { formatDate, formatCost, formatDuration, formatTokens } from "@/lib/utils";
import type { ReviewResponse } from "@/types/api";

export default function ReviewDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [review, setReview] = useState<ReviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [severityFilter, setSeverityFilter] = useState("all");
  const [tab, setTab] = useState<"findings" | "diff">("findings");

  const fetchReview = useCallback(async () => {
    try {
      const data = await api.get<ReviewResponse>(`/reviews/${id}`);
      setReview(data);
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
      <Topbar title="Review Detail">
        <Link href="/dashboard/reviews" className="text-xs text-slate-500 hover:text-slate-300">
          ← Back to reviews
        </Link>
      </Topbar>

      <main className="flex-1 overflow-y-auto p-6 space-y-6">
        {loading ? (
          <div className="space-y-4">
            <Skeleton className="h-32 w-full" />
            <Skeleton className="h-48 w-full" />
          </div>
        ) : !review ? (
          <div className="flex h-64 items-center justify-center text-slate-500">
            Review not found
          </div>
        ) : (
          <>
            <Card>
              <CardContent className="pt-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-3">
                      <span className="font-mono text-lg font-bold text-slate-100">
                        PR #{review.pr_number}
                      </span>
                      <StatusBadge status={review.status} />
                    </div>
                    {review.summary && (
                      <p className="text-sm text-slate-400 max-w-2xl">{review.summary}</p>
                    )}
                    <p className="text-xs text-slate-600">{formatDate(review.created_at)}</p>
                    <div className="mt-2">
                      <AutoFixButton reviewId={id} />
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-3">
                    <div className="text-right">
                      <p className="text-xs text-slate-500">Cost</p>
                      <p className="font-mono text-sm font-medium text-slate-200">
                        {formatCost(review.cost_usd)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-slate-500">Duration</p>
                      <p className="font-mono text-sm font-medium text-slate-200">
                        {formatDuration(review.duration_ms)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-slate-500">Tokens In</p>
                      <p className="font-mono text-sm font-medium text-slate-200">
                        {formatTokens(review.input_tokens)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-slate-500">Tokens Out</p>
                      <p className="font-mono text-sm font-medium text-slate-200">
                        {formatTokens(review.output_tokens)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-slate-500">Findings</p>
                      <p className="font-mono text-sm font-medium text-slate-200">
                        {review.comments.length}
                      </p>
                    </div>
                    {review.filtered_finding_count != null && review.filtered_finding_count > 0 && (
                      <div className="text-right">
                        <p className="text-xs text-slate-500">Filtered</p>
                        <p className="font-mono text-sm font-medium text-amber-400">
                          {review.filtered_finding_count}
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>

            <div className="flex gap-1 rounded-lg bg-slate-900 p-1 w-fit">
              <button
                onClick={() => setTab("findings")}
                className={`rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${
                  tab === "findings"
                    ? "bg-slate-800 text-slate-100"
                    : "text-slate-500 hover:text-slate-300"
                }`}
              >
                Findings ({review.comments.length})
              </button>
              <button
                onClick={() => setTab("diff")}
                className={`rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${
                  tab === "diff"
                    ? "bg-slate-800 text-slate-100"
                    : "text-slate-500 hover:text-slate-300"
                }`}
              >
                Diff View
              </button>
            </div>

            {tab === "findings" ? (
              <Card>
                <CardHeader className="flex flex-row items-center justify-between">
                  <CardTitle>Findings</CardTitle>
                  <div className="flex flex-wrap gap-2">
                    {["all", "critical", "high", "medium", "low"].map((s) => (
                      <button
                        key={s}
                        onClick={() => setSeverityFilter(s)}
                        className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                          severityFilter === s
                            ? "bg-indigo-600 text-white"
                            : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                        }`}
                      >
                        {s === "all"
                          ? `All (${review.comments.length})`
                          : `${s[0].toUpperCase() + s.slice(1)} (${review.comments.filter((c) => c.severity === s).length})`}
                      </button>
                    ))}
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  {filtered.length === 0 ? (
                    <p className="py-8 text-center text-sm text-slate-600">
                      No findings for this filter
                    </p>
                  ) : (
                    filtered.map((finding) => (
                      <FindingCard key={finding.id} finding={finding} reviewId={id} />
                    ))
                  )}
                </CardContent>
              </Card>
            ) : (
              <DiffView reviewId={id} />
            )}
          </>
        )}
      </main>
    </div>
  );
}
