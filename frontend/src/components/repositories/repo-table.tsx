"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatCost } from "@/lib/utils";
import type { RepositoryResponse, RepositoryMetrics } from "@/types/api";

interface RepoTableProps {
  repos: RepositoryResponse[];
  metrics?: Record<string, RepositoryMetrics>;
  loading: boolean;
  onUpdated: (repo: RepositoryResponse) => void;
  onDeleted: (id: string) => void;
}

export function RepoTable({ repos, metrics, loading, onUpdated, onDeleted }: RepoTableProps) {
  const [actionId, setActionId] = useState<string | null>(null);
  const toast = useToast();

  async function toggleActive(repo: RepositoryResponse) {
    setActionId(repo.id);
    try {
      const updated = await api.patch<RepositoryResponse>(`/repositories/${repo.id}`, {
        is_active: !repo.is_active,
      });
      onUpdated(updated);
    } catch (err) {
      toast.error(errorMessage(err, "updateRepo"));
    } finally {
      setActionId(null);
    }
  }

  async function deleteRepo(id: string) {
    if (!confirm("Remove this repository?")) return;
    setActionId(id);
    try {
      await api.delete(`/repositories/${id}`);
      onDeleted(id);
    } catch (err) {
      toast.error(errorMessage(err, "removeRepo"));
    } finally {
      setActionId(null);
    }
  }

  if (loading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-16 w-full rounded-xl" />
        ))}
      </div>
    );
  }

  if (repos.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 py-16 text-center">
        <svg className="mb-3 h-10 w-10 text-slate-700" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
        </svg>
        <p className="text-sm font-medium text-slate-400">No repositories yet</p>
        <p className="mt-1 text-xs text-slate-600">Add a GitHub repository to get started</p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-slate-800 overflow-hidden">
      <table className="w-full">
        <thead>
          <tr className="border-b border-slate-800 bg-slate-900/60">
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Repository</th>
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Status</th>
            <th className="px-4 py-3 text-center text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Reviews</th>
            <th className="px-4 py-3 text-center text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Findings</th>
            <th className="px-4 py-3 text-center text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Avg Cost</th>
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Added</th>
            <th className="px-4 py-3 text-right text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/50 bg-slate-900/80">
          {repos.map((repo) => {
            const m = metrics?.[repo.id];
            return (
              <tr key={repo.id} className="transition-colors hover:bg-[#1e293b]">
                <td className="px-4 py-3">
                  <span className="font-mono text-[13px] text-slate-300">
                    {repo.github_owner}/{repo.github_repo}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <div className="flex flex-col gap-1">
                    <Badge variant={repo.is_active ? "success" : "default"}>
                      {repo.is_active ? "Active" : "Inactive"}
                    </Badge>
                    <Badge variant={repo.webhook_registered ? "info" : "warning"}>
                      {repo.webhook_registered ? "Webhook ✓" : "Webhook pending"}
                    </Badge>
                  </div>
                </td>
                <td className="px-4 py-3 text-center text-[13px] tabular-nums text-slate-300">{m?.review_count ?? "—"}</td>
                <td className="px-4 py-3 text-center text-[13px] tabular-nums text-slate-300">{m?.total_findings ?? "—"}</td>
                <td className="px-4 py-3 text-center font-mono text-[13px] text-slate-400">{m?.avg_cost_usd != null ? formatCost(m.avg_cost_usd) : "—"}</td>
                <td className="px-4 py-3 text-[11px] text-slate-500">{formatDate(repo.created_at)}</td>
                <td className="px-4 py-3">
                  <div className="flex justify-end gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => void toggleActive(repo)}
                      disabled={actionId === repo.id}
                    >
                      {repo.is_active ? "Disable" : "Enable"}
                    </Button>
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={() => void deleteRepo(repo.id)}
                      disabled={actionId === repo.id}
                    >
                      Remove
                    </Button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
