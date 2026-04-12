"use client";

import { useCallback, useEffect, useState } from "react";
import { Topbar } from "@/components/layout/topbar";
import { StatsCards } from "@/components/dashboard/stats-cards";
import { RecentReviews } from "@/components/dashboard/recent-reviews";
import { ReviewChart } from "@/components/dashboard/review-chart";
import { TopRepos } from "@/components/dashboard/top-repos";
import { LiveIndicator } from "@/components/dashboard/live-indicator";
import { useSSE } from "@/lib/sse";
import { api } from "@/lib/api";
import type { MetricsOverview, MetricsTrends, ReviewResponse, RepositoryMetrics } from "@/types/api";

export default function DashboardPage() {
  const [overview, setOverview] = useState<MetricsOverview | null>(null);
  const [trends, setTrends] = useState<MetricsTrends | null>(null);
  const [reviews, setReviews] = useState<ReviewResponse[]>([]);
  const [repoMetrics, setRepoMetrics] = useState<RepositoryMetrics[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeReview, setActiveReview] = useState<{ repo?: string; prNumber?: number } | null>(null);

  const fetchData = useCallback(async () => {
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

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <Topbar title="Overview">
        <LiveIndicator active={activeReview !== null} repo={activeReview?.repo} prNumber={activeReview?.prNumber} />
      </Topbar>
      <main className="flex-1 overflow-y-auto p-6 space-y-6">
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
