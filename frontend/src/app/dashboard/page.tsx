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
import { Button } from "@/components/ui/button";
import { Icon, Spinner } from "@/components/ui/icon";
import { AddRepoDialog } from "@/components/repositories/add-repo-dialog";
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
  const [dialogOpen, setDialogOpen] = useState(false);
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
    <>
      <DashboardNavbar title="Overview" eyebrow="Dashboard">
        <LiveIndicator active={activeReview !== null} repo={activeReview?.repo} prNumber={activeReview?.prNumber} />
        <Button variant="secondary" onClick={runDemo} disabled={demoRunning || activeReview !== null}>
          {demoRunning ? <Spinner className="h-3.5 w-3.5" /> : <Icon name="bolt" size={16} />}
          {demoRunning ? "Agent running…" : "Run demo review"}
        </Button>
        <Button onClick={() => setDialogOpen(true)}>
          <Icon name="plus" size={16} />
          Add repository
        </Button>
      </DashboardNavbar>
      <main className="flex w-full max-w-content flex-col gap-6 px-8 pt-7 pb-12 max-md:px-4">
        {loadError && <LoadError message={loadError} onRetry={() => void fetchData()} />}
        <StatsCards data={overview} loading={loading} />
        <div className="flex flex-wrap gap-5">
          <ReviewChart data={trends?.reviews_per_day ?? []} loading={loading} className="flex-[2_1_480px]" />
          <TopRepos metrics={repoMetrics} loading={loading} className="flex-[1_1_300px]" />
        </div>
        <RecentReviews reviews={reviews} loading={loading} />
      </main>
      <AddRepoDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        onAdded={() => {
          setDialogOpen(false);
          void fetchData();
        }}
      />
    </>
  );
}
