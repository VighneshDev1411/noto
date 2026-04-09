"use client";

import { useCallback, useEffect, useState } from "react";
import { Topbar } from "@/components/layout/topbar";
import { StatsCards } from "@/components/dashboard/stats-cards";
import { RecentReviews } from "@/components/dashboard/recent-reviews";
import { ReviewChart } from "@/components/dashboard/review-chart";
import { api } from "@/lib/api";
import type { MetricsOverview, MetricsTrends, ReviewResponse } from "@/types/api";

export default function DashboardPage() {
  const [overview, setOverview] = useState<MetricsOverview | null>(null);
  const [trends, setTrends] = useState<MetricsTrends | null>(null);
  const [reviews, setReviews] = useState<ReviewResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      const [ov, tr, rv] = await Promise.all([
        api.get<MetricsOverview>("/metrics/overview"),
        api.get<MetricsTrends>("/metrics/trends"),
        api.get<ReviewResponse[]>("/reviews?limit=5"),
      ]);
      setOverview(ov);
      setTrends(tr);
      setReviews(rv);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchData();
  }, [fetchData]);

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <Topbar title="Overview" />
      <main className="flex-1 overflow-y-auto p-6 space-y-6">
        <StatsCards data={overview} loading={loading} />
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          <ReviewChart data={trends?.reviews_per_day ?? []} loading={loading} />
          <RecentReviews reviews={reviews} loading={loading} />
        </div>
      </main>
    </div>
  );
}
