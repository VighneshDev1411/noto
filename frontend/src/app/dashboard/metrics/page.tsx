"use client";

import { useCallback, useEffect, useState } from "react";
import { Topbar } from "@/components/layout/topbar";
import { KpiCards } from "@/components/metrics/kpi-cards";
import { TrendChart } from "@/components/metrics/trend-chart";
import { FeedbackChart } from "@/components/metrics/feedback-chart";
import { AccuracyTab } from "@/components/metrics/accuracy-tab";
import { api } from "@/lib/api";
import type { MetricsOverview, MetricsTrends, MetricsFeedback } from "@/types/api";

export default function MetricsPage() {
  const [overview, setOverview] = useState<MetricsOverview | null>(null);
  const [trends, setTrends] = useState<MetricsTrends | null>(null);
  const [feedback, setFeedback] = useState<MetricsFeedback | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<"overview" | "accuracy">("overview");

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
        <div className="flex gap-1 rounded-lg bg-slate-900 p-1 w-fit">
          <button
            onClick={() => setTab("overview")}
            className={`rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${
              tab === "overview"
                ? "bg-slate-800 text-slate-100"
                : "text-slate-500 hover:text-slate-300"
            }`}
          >
            Overview
          </button>
          <button
            onClick={() => setTab("accuracy")}
            className={`rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${
              tab === "accuracy"
                ? "bg-slate-800 text-slate-100"
                : "text-slate-500 hover:text-slate-300"
            }`}
          >
            Accuracy
          </button>
        </div>

        {tab === "overview" ? (
          <>
            <KpiCards overview={overview} feedback={feedback} />
            <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
              <div className="xl:col-span-2">
                <TrendChart trends={trends} loading={loading} />
              </div>
              <FeedbackChart feedback={feedback} loading={loading} />
            </div>
          </>
        ) : (
          <AccuracyTab />
        )}
      </main>
    </div>
  );
}
