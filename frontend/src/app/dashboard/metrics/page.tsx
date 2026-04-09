"use client";

import { useCallback, useEffect, useState } from "react";
import { Topbar } from "@/components/layout/topbar";
import { KpiCards } from "@/components/metrics/kpi-cards";
import { TrendChart } from "@/components/metrics/trend-chart";
import { FeedbackChart } from "@/components/metrics/feedback-chart";
import { api } from "@/lib/api";
import type { MetricsOverview, MetricsTrends, MetricsFeedback } from "@/types/api";

export default function MetricsPage() {
  const [overview, setOverview] = useState<MetricsOverview | null>(null);
  const [trends, setTrends] = useState<MetricsTrends | null>(null);
  const [feedback, setFeedback] = useState<MetricsFeedback | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      const [ov, tr, fb] = await Promise.all([
        api.get<MetricsOverview>("/metrics/overview"),
        api.get<MetricsTrends>("/metrics/trends?days=30"),
        api.get<MetricsFeedback>("/metrics/feedback"),
      ]);
      setOverview(ov);
      setTrends(tr);
      setFeedback(fb);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchData();
  }, [fetchData]);

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <Topbar title="Metrics" />
      <main className="flex-1 overflow-y-auto p-6 space-y-6">
        <KpiCards overview={overview} feedback={feedback} />
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
          <div className="xl:col-span-2">
            <TrendChart trends={trends} loading={loading} />
          </div>
          <FeedbackChart feedback={feedback} loading={loading} />
        </div>
      </main>
    </div>
  );
}
