import { StatTile } from "@/components/ui/stat-tile";
import { formatCost } from "@/lib/utils";
import type { MetricsOverview, MetricsFeedback } from "@/types/api";

interface KpiCardsProps {
  overview: MetricsOverview | null;
  feedback: MetricsFeedback | null;
}

function targetLine(target: string, met: boolean | null): string {
  if (met === null) return `Target ${target}`;
  return `Target ${target} · ${met ? "on target" : "below target"}`;
}

export function KpiCards({ overview, feedback }: KpiCardsProps) {
  const totalFeedback = feedback?.total_feedback ?? 0;
  const falsePosCount = (feedback?.signal_breakdown?.false_positive ?? 0) + (feedback?.signal_breakdown?.dismissed ?? 0);
  const acceptedCount = feedback?.signal_breakdown?.accepted ?? 0;

  const falsePosPct = totalFeedback > 0 ? Math.round((falsePosCount / totalFeedback) * 100) : null;
  const acceptedPct = totalFeedback > 0 ? Math.round((acceptedCount / totalFeedback) * 100) : null;
  const avgCost = overview?.avg_cost_usd ?? null;
  const avgDurationS = overview?.avg_duration_ms != null ? overview.avg_duration_ms / 1000 : null;

  return (
    <div className="grid grid-cols-[repeat(auto-fit,minmax(210px,1fr))] gap-4">
      <StatTile
        label="Acceptance rate"
        value={<span className="font-mono">{acceptedPct !== null ? `${acceptedPct}%` : "—"}</span>}
        sub={targetLine("≥75%", acceptedPct !== null ? acceptedPct >= 75 : null)}
      />
      <StatTile
        label="False positive rate"
        value={<span className="font-mono">{falsePosPct !== null ? `${falsePosPct}%` : "—"}</span>}
        sub={targetLine("≤25%", falsePosPct !== null ? falsePosPct <= 25 : null)}
      />
      <StatTile
        label="Avg cost / review"
        value={<span className="font-mono">{formatCost(avgCost)}</span>}
        sub={targetLine("≤$0.15", avgCost !== null ? avgCost <= 0.15 : null)}
      />
      <StatTile
        label="Avg review time"
        value={<span className="font-mono">{avgDurationS !== null ? `${avgDurationS.toFixed(1)}s` : "—"}</span>}
        sub={targetLine("≤90s", avgDurationS !== null ? avgDurationS <= 90 : null)}
      />
    </div>
  );
}
