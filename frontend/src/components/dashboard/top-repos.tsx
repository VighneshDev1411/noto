import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { RepositoryMetrics } from "@/types/api";

interface TopReposProps {
  metrics: RepositoryMetrics[];
  loading: boolean;
}

function AvgFindingsBar({ value, max }: { value: number; max: number }) {
  const pct = max > 0 ? Math.min((value / max) * 100, 100) : 0;
  const color = pct >= 80 ? "bg-emerald-500" : pct >= 50 ? "bg-amber-500" : "bg-red-500";
  return (
    <div className="flex items-center gap-2">
      <div className="h-1 w-12 rounded-full bg-slate-800 overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-[11px] tabular-nums text-slate-400">{value}</span>
    </div>
  );
}

export function TopRepos({ metrics, loading }: TopReposProps) {
  if (loading) {
    return (
      <Card>
        <div className="px-5 pt-4 pb-3 border-b border-slate-800">
          <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Top Repositories</p>
        </div>
        <div className="divide-y divide-slate-800">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="flex items-center justify-between px-5 py-3">
              <Skeleton className="h-4 w-36" />
              <Skeleton className="h-4 w-12" />
            </div>
          ))}
        </div>
      </Card>
    );
  }

  const sorted = [...metrics]
    .sort((a, b) => b.review_count - a.review_count)
    .slice(0, 5);

  if (sorted.length === 0) {
    return (
      <Card>
        <div className="px-5 pt-4 pb-3 border-b border-slate-800">
          <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Top Repositories</p>
        </div>
        <div className="flex h-40 items-center justify-center">
          <p className="text-sm text-slate-600">No repository data yet</p>
        </div>
      </Card>
    );
  }

  const maxFindings = Math.max(...sorted.map((m) => m.total_findings), 1);

  return (
    <Card>
      <div className="px-5 pt-4 pb-3 border-b border-slate-800">
        <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Top Repositories</p>
      </div>
      <div>
        <div className="grid grid-cols-[1fr_auto_auto] gap-x-6 px-5 py-2 border-b border-slate-800/60">
          <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600">Repository</p>
          <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600 text-right">Reviews</p>
          <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600 text-right w-28">Findings</p>
        </div>
        <div className="divide-y divide-slate-800/50">
          {sorted.map((m) => (
            <div key={m.repository_id} className="grid grid-cols-[1fr_auto_auto] gap-x-6 items-center px-5 py-[10px]">
              <div className="min-w-0">
                <p className="truncate text-[13px] text-slate-300">{m.github_repo}</p>
                <p className="text-[11px] text-slate-600">{m.github_owner}</p>
              </div>
              <p className="text-[13px] tabular-nums text-slate-400 text-right">{m.review_count}</p>
              <div className="flex justify-end w-28">
                <AvgFindingsBar value={m.total_findings} max={maxFindings} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}
