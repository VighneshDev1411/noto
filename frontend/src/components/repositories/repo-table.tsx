"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Card } from "@/components/ui/card";
import { Icon } from "@/components/ui/icon";
import { th, td } from "@/components/reviews/review-rows";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { useToast } from "@/components/ui/toast";
import { formatCost, formatRelative } from "@/lib/utils";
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
      <Card className="flex flex-col gap-3 p-6">
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-12 w-full rounded-xl" />
        ))}
      </Card>
    );
  }

  if (repos.length === 0) {
    return (
      <Card className="flex flex-col items-center gap-3 px-6 py-16 text-center">
        <span className="flex h-11 w-11 items-center justify-center rounded-[12px] bg-accent-soft text-accent">
          <Icon name="folder" size={22} />
        </span>
        <p className="font-medium text-ink">No repositories yet</p>
        <p className="text-sm text-ink-2">Add a GitHub repository to start reviewing pull requests.</p>
      </Card>
    );
  }

  return (
    <Card className="overflow-hidden pt-2">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[820px] border-collapse text-sm">
          <thead>
            <tr className="border-b border-grid">
              <th scope="col" className={th}>Repository</th>
              <th scope="col" className={th}>Status</th>
              <th scope="col" className={th}>Reviews</th>
              <th scope="col" className={th}>Findings</th>
              <th scope="col" className={th}>Avg cost</th>
              <th scope="col" className={th}>Added</th>
              <th scope="col" className={`${th} text-right`}>
                <span className="sr-only">Actions</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {repos.map((repo) => {
              const m = metrics?.[repo.id];
              const busy = actionId === repo.id;
              const name = `${repo.github_owner}/${repo.github_repo}`;
              return (
                <tr key={repo.id} className="border-b border-grid transition-colors duration-200 last:border-0 hover:bg-surface-muted">
                  <td className={`${td} font-mono text-[13px] text-ink`}>{name}</td>
                  <td className={td}>
                    <div className="flex flex-wrap gap-1.5">
                      <Badge variant={repo.is_active ? "success" : "default"}>{repo.is_active ? "Active" : "Inactive"}</Badge>
                      <Badge variant={repo.webhook_registered ? "default" : "warning"}>
                        {repo.webhook_registered ? "Webhook live" : "Webhook pending"}
                      </Badge>
                    </div>
                  </td>
                  <td className={`${td} font-mono text-[13px] text-ink-2`}>{m?.review_count ?? "—"}</td>
                  <td className={`${td} font-mono text-[13px] text-ink-2`}>{m?.total_findings ?? "—"}</td>
                  <td className={`${td} font-mono text-[13px] text-ink-2`}>{m?.avg_cost_usd != null ? formatCost(m.avg_cost_usd) : "—"}</td>
                  <td className={`${td} whitespace-nowrap font-mono text-xs text-ink-muted`}>
                    <time dateTime={repo.created_at}>{formatRelative(repo.created_at)}</time>
                  </td>
                  <td className={td}>
                    <div className="flex justify-end gap-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => void toggleActive(repo)}
                        disabled={busy}
                        aria-label={`${repo.is_active ? "Disable" : "Enable"} ${name}`}
                      >
                        {repo.is_active ? "Disable" : "Enable"}
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => void deleteRepo(repo.id)}
                        disabled={busy}
                        aria-label={`Remove ${name}`}
                        className="hover:bg-critical-bg hover:text-critical-fg"
                      >
                        <Icon name="trash" size={14} />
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
    </Card>
  );
}
