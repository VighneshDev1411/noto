import { Skeleton } from "@/components/ui/skeleton";
import { StatTile } from "@/components/ui/stat-tile";
import { formatCost, formatDuration } from "@/lib/utils";
import type { MetricsOverview } from "@/types/api";

interface StatsCardsProps {
  data: MetricsOverview | null;
  loading: boolean;
}

const grid = "grid grid-cols-[repeat(auto-fit,minmax(210px,1fr))] gap-4";

export function StatsCards({ data, loading }: StatsCardsProps) {
  if (loading) {
    return (
      <div className={grid}>
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-[128px]" />
        ))}
      </div>
    );
  }

  const total = data?.total_reviews ?? 0;
  const completed = data?.status_breakdown?.completed ?? 0;
  const successRate = total > 0 ? Math.round((completed / total) * 100) : 0;

  return (
    <div className={grid}>
      <StatTile label="Reviews" value={<span className="font-mono">{total}</span>} sub={`${successRate}% completed`} />
      <StatTile
        label="Findings posted"
        value={<span className="font-mono">{data?.total_findings ?? 0}</span>}
        sub="Across all reviews"
      />
      <StatTile
        label="Avg cost"
        value={<span className="font-mono">{formatCost(data?.avg_cost_usd ?? null)}</span>}
        sub="Claude API usage per review"
      />
      <StatTile
        label="Avg time"
        value={<span className="font-mono">{formatDuration(data?.avg_duration_ms ?? null)}</span>}
        sub="Webhook to review posted"
      />
    </div>
  );
}
