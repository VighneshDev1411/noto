"use client";

import { useCallback, useEffect, useState } from "react";
import { DashboardNavbar } from "@/components/layout/dashboard-navbar";
import { ReviewTable, STATUS_FILTERS, type StatusFilter } from "@/components/reviews/review-table";
import { api } from "@/lib/api";
import { LoadError } from "@/components/ui/load-error";
import { FilterPill } from "@/components/ui/filter-pill";
import { errorMessage } from "@/lib/errors";
import type { ReviewResponse } from "@/types/api";

const FILTER_LABELS: Record<StatusFilter, string> = {
  all: "All",
  completed: "Completed",
  running: "Running",
  pending: "Pending",
  failed: "Failed",
};

export default function ReviewsPage() {
  const [reviews, setReviews] = useState<ReviewResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");

  const fetchReviews = useCallback(async () => {
    setLoadError(null);
    try {
      const data = await api.get<ReviewResponse[]>("/reviews?limit=100");
      setReviews(data);
    } catch (e) {
      setLoadError(errorMessage(e, "load"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchReviews();
  }, [fetchReviews]);

  const filterCount = statusFilter === "all"
    ? reviews.length
    : reviews.filter((r) => r.status === statusFilter).length;

  return (
    <>
      <DashboardNavbar title="Reviews" eyebrow="Dashboard" />
      <main className="flex w-full max-w-content flex-col gap-6 px-8 pt-7 pb-12 max-md:px-4">
        {loadError && <LoadError message={loadError} onRetry={() => void fetchReviews()} />}
        <div className="flex flex-wrap items-center gap-2">
          <div role="group" aria-label="Filter by status" className="flex flex-wrap gap-2">
            {STATUS_FILTERS.map((s) => (
              <FilterPill key={s} selected={statusFilter === s} onClick={() => setStatusFilter(s)}>
                {FILTER_LABELS[s]}
              </FilterPill>
            ))}
          </div>
          <span aria-live="polite" className="ml-auto font-mono text-[13px] text-ink-muted">
            {filterCount} review{filterCount !== 1 ? "s" : ""}
          </span>
        </div>
        <ReviewTable reviews={reviews} loading={loading} statusFilter={statusFilter} onStatusFilter={setStatusFilter} />
      </main>
    </>
  );
}
