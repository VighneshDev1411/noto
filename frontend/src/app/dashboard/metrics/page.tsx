"use client";

import { useCallback, useEffect, useState } from "react";
import { DashboardNavbar } from "@/components/layout/dashboard-navbar";
import { KpiCards } from "@/components/metrics/kpi-cards";
import { TrendChart } from "@/components/metrics/trend-chart";
import { FeedbackChart } from "@/components/metrics/feedback-chart";
import { AccuracyTab } from "@/components/metrics/accuracy-tab";
import { api } from "@/lib/api";
import { LoadError } from "@/components/ui/load-error";
import { SegmentedTabs } from "@/components/ui/segmented-tabs";
import { errorMessage } from "@/lib/errors";
import type { MetricsOverview, MetricsTrends, MetricsFeedback } from "@/types/api";

export default function MetricsPage() {
  const [overview, setOverview] = useState<MetricsOverview | null>(null);
  const [trends, setTrends] = useState<MetricsTrends | null>(null);
  const [feedback, setFeedback] = useState<MetricsFeedback | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [tab, setTab] = useState<"overview" | "accuracy">("overview");

  const fetchData = useCallback(async () => {
    setLoadError(null);
    try {
      const [ov, tr, fb] = await Promise.all([
        api.get<MetricsOverview>("/metrics/overview"),
        api.get<MetricsTrends>("/metrics/trends?days=30"),
        api.get<MetricsFeedback>("/metrics/feedback"),
      ]);
      setOverview(ov);
      setTrends(tr);
      setFeedback(fb);
    } catch (e) {
      setLoadError(errorMessage(e, "load"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchData();
  }, [fetchData]);

  return (
    <>
      <DashboardNavbar title={tab === "accuracy" ? "Review accuracy" : "Usage"} eyebrow="Metrics">
        <SegmentedTabs
          label="Metrics view"
          value={tab}
          onChange={setTab}
          tabs={[
            { value: "overview", label: "Usage" },
            { value: "accuracy", label: "Accuracy" },
          ]}
        />
      </DashboardNavbar>
      <main role="tabpanel" aria-label={tab === "accuracy" ? "Accuracy" : "Usage"} className="flex w-full max-w-content flex-col gap-6 px-8 pt-7 pb-12 max-md:px-4">
        {loadError && <LoadError message={loadError} onRetry={() => void fetchData()} />}
        {tab === "overview" ? (
          <>
            <KpiCards overview={overview} feedback={feedback} />
            <TrendChart trends={trends} loading={loading} />
            <FeedbackChart feedback={feedback} loading={loading} />
          </>
        ) : (
          <AccuracyTab feedback={feedback} />
        )}
      </main>
    </>
  );
}
