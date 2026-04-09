"use client";

import { useCallback, useEffect, useState } from "react";
import { Topbar } from "@/components/layout/topbar";
import { RepoTable } from "@/components/repositories/repo-table";
import { AddRepoDialog } from "@/components/repositories/add-repo-dialog";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { RepositoryResponse } from "@/types/api";

export default function RepositoriesPage() {
  const [repos, setRepos] = useState<RepositoryResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);

  const fetchRepos = useCallback(async () => {
    try {
      const data = await api.get<RepositoryResponse[]>("/repositories");
      setRepos(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchRepos();
  }, [fetchRepos]);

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
      <Topbar title="Repositories">
        <Button size="sm" onClick={() => setDialogOpen(true)}>
          <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          Add Repository
        </Button>
      </Topbar>

      <main className="flex-1 overflow-y-auto p-6">
        <RepoTable
          repos={repos}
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
