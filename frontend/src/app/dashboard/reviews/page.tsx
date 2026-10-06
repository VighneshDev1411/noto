"use client";

import { useCallback, useEffect, useState } from "react";
import { DashboardNavbar } from "@/components/layout/dashboard-navbar";
import { ReviewTable, STATUS_FILTERS, type StatusFilter } from "@/components/reviews/review-table";
import { api } from "@/lib/api";
import { LoadError } from "@/components/ui/load-error";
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
    <div className="flex flex-1 flex-col overflow-hidden">
      <DashboardNavbar title="Reviews">
        <div className="flex items-center gap-1">
          {STATUS_FILTERS.map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`rounded-md px-3 py-1 text-[12px] font-medium transition-colors ${
                statusFilter === s
                  ? "bg-indigo-500/20 text-indigo-400 border border-indigo-500/30"
                  : "text-slate-500 hover:text-slate-300 border border-transparent"
              }`}
            >
              {FILTER_LABELS[s]}
            </button>
          ))}
        </div>
        <span className="text-[12px] text-slate-600 ml-2">
          {filterCount} review{filterCount !== 1 ? "s" : ""}
        </span>
      </DashboardNavbar>
      <main className="flex-1 overflow-y-auto p-6">
        {loadError && <LoadError message={loadError} onRetry={() => void fetchReviews()} className="mb-6" />}
        <ReviewTable
          reviews={reviews}
          loading={loading}
          statusFilter={statusFilter}
          onStatusFilter={setStatusFilter}
        />
      </main>
    </div>
  );
}
