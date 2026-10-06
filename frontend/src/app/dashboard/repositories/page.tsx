"use client";

import { useCallback, useEffect, useState } from "react";
import { DashboardNavbar } from "@/components/layout/dashboard-navbar";
import { RepoTable } from "@/components/repositories/repo-table";
import { AddRepoDialog } from "@/components/repositories/add-repo-dialog";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { LoadError } from "@/components/ui/load-error";
import { errorMessage } from "@/lib/errors";
import type { RepositoryResponse, RepositoryMetrics } from "@/types/api";

export default function RepositoriesPage() {
  const [repos, setRepos] = useState<RepositoryResponse[]>([]);
  const [metrics, setMetrics] = useState<Record<string, RepositoryMetrics>>({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);

  const fetchData = useCallback(async () => {
    setLoadError(null);
    try {
      const [repoData, metricsData] = await Promise.all([
        api.get<RepositoryResponse[]>("/repositories"),
        api.get<RepositoryMetrics[]>("/metrics/repositories"),
      ]);
      setRepos(repoData);
      const map: Record<string, RepositoryMetrics> = {};
      for (const m of metricsData) {
        map[m.repository_id] = m;
      }
      setMetrics(map);
    } catch (e) {
      setLoadError(errorMessage(e, "load"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchData();
  }, [fetchData]);

  function handleAdded(repo: RepositoryResponse) {
    setRepos((prev) => [repo, ...prev]);
  }

  function handleUpdated(updated: RepositoryResponse) {
    setRepos((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
  }

  function handleDeleted(id: string) {
    setRepos((prev) => prev.filter((r) => r.id !== id));
  }

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <DashboardNavbar title="Repositories">
        <Button size="sm" onClick={() => setDialogOpen(true)}>
          <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          Add Repository
        </Button>
      </DashboardNavbar>

      <main className="flex-1 overflow-y-auto p-6">
        {loadError && <LoadError message={loadError} onRetry={() => void fetchData()} className="mb-6" />}
        <RepoTable
          repos={repos}
          metrics={metrics}
          loading={loading}
          onUpdated={handleUpdated}
          onDeleted={handleDeleted}
        />
      </main>

      <AddRepoDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        onAdded={handleAdded}
      />
    </div>
  );
}
