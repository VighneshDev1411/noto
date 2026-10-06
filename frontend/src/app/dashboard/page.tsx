"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { DashboardNavbar } from "@/components/layout/dashboard-navbar";
import { StatsCards } from "@/components/dashboard/stats-cards";
import { RecentReviews } from "@/components/dashboard/recent-reviews";
import { ReviewChart } from "@/components/dashboard/review-chart";
import { TopRepos } from "@/components/dashboard/top-repos";
import { LiveIndicator } from "@/components/dashboard/live-indicator";
import { useSSE } from "@/lib/sse";
import { api } from "@/lib/api";
import { LoadError } from "@/components/ui/load-error";
import { errorMessage } from "@/lib/errors";
import { useToast } from "@/components/ui/toast";
import type { MetricsOverview, MetricsTrends, ReviewResponse, RepositoryMetrics } from "@/types/api";

export default function DashboardPage() {
  const router = useRouter();
  const [overview, setOverview] = useState<MetricsOverview | null>(null);
  const [trends, setTrends] = useState<MetricsTrends | null>(null);
  const [reviews, setReviews] = useState<ReviewResponse[]>([]);
  const [repoMetrics, setRepoMetrics] = useState<RepositoryMetrics[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [activeReview, setActiveReview] = useState<{ repo?: string; prNumber?: number } | null>(null);
  const [demoRunning, setDemoRunning] = useState(false);
  const toast = useToast();

  const fetchData = useCallback(async () => {
    setLoadError(null);
    try {
      const [ov, tr, rv, rm] = await Promise.all([
        api.get<MetricsOverview>("/metrics/overview"),
        api.get<MetricsTrends>("/metrics/trends"),
        api.get<ReviewResponse[]>("/reviews?limit=5"),
        api.get<RepositoryMetrics[]>("/metrics/repositories"),
      ]);
      setOverview(ov);
      setTrends(tr);
      setReviews(rv);
      setRepoMetrics(rm);
    } catch (e) {
      setLoadError(errorMessage(e, "load"));
    } finally {
      setLoading(false);
    }
  }, []);

  useSSE((event) => {
    if (event.event === "review_started") {
      setActiveReview({
        repo: event.data.repo as string | undefined,
        prNumber: event.data.pr_number as number | undefined,
      });
    }
    if (event.event === "review_completed" || event.event === "review_failed") {
      setActiveReview(null);
      void fetchData();
    }
  });

  useEffect(() => {
    void fetchData();
  }, [fetchData]);

  const runDemo = async () => {
    setDemoRunning(true);
    try {
      const review = await api.post<ReviewResponse>("/demo/run", {});
      void fetchData();
      router.push(`/dashboard/reviews/${review.id}`);
    } catch (err) {
      setDemoRunning(false);
      toast.error(errorMessage(err, "demo"));
    }
  };

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <DashboardNavbar title="Overview">
        <div className="flex items-center gap-3">
          <LiveIndicator active={activeReview !== null} repo={activeReview?.repo} prNumber={activeReview?.prNumber} />
          <button
            onClick={runDemo}
            disabled={demoRunning || activeReview !== null}
            className="flex items-center gap-2 rounded-md bg-violet-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {demoRunning ? (
              <>
                <span className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-white border-t-transparent" />
                Agent running…
              </>
            ) : (
              <>
                ▶ Run Demo Review
              </>
            )}
          </button>
        </div>
      </DashboardNavbar>
      <main className="flex-1 overflow-y-auto p-6 space-y-6">
        {loadError && <LoadError message={loadError} onRetry={() => void fetchData()} />}
        <StatsCards data={overview} loading={loading} />
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          <ReviewChart data={trends?.reviews_per_day ?? []} loading={loading} />
          <RecentReviews reviews={reviews} loading={loading} />
        </div>
        <TopRepos metrics={repoMetrics} loading={loading} />
      </main>
    </div>
  );
}
