import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import type { RepositoryMetrics } from "@/types/api";

interface TopReposProps {
  metrics: RepositoryMetrics[];
  loading: boolean;
  className?: string;
}

export function TopRepos({ metrics, loading, className }: TopReposProps) {
  const sorted = [...metrics].sort((a, b) => b.review_count - a.review_count).slice(0, 5);
  const max = Math.max(...sorted.map((m) => m.review_count), 1);

  return (
    <Card className={cn("flex min-w-0 flex-col gap-5 p-6", className)}>
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="text-[17px] font-medium text-ink">Top repositories</h2>
        <span className="font-mono text-xs text-ink-muted">by reviews</span>
      </div>

      {loading ? (
        <div className="flex flex-col gap-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-8 rounded-lg" />
          ))}
        </div>
      ) : sorted.length === 0 ? (
        <p className="flex flex-1 items-center justify-center rounded-2xl bg-bg py-10 text-sm text-ink-muted">
          No repository data yet
        </p>
      ) : (
        <ul className="flex flex-col gap-4">
          {sorted.map((m) => (
            <li key={m.repository_id} className="flex flex-col gap-2">
              <div className="flex items-baseline justify-between gap-3">
                <span className="truncate font-mono text-[13px] text-ink">
                  {m.github_owner}/{m.github_repo}
                </span>
                <span className="shrink-0 font-mono text-[13px] text-ink-2">{m.review_count}</span>
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-track">
                <div className="h-full rounded-full bg-accent" style={{ width: `${(m.review_count / max) * 100}%` }} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
