import { Card } from "@/components/ui/card";
import { formatCost } from "@/lib/utils";
import type { MetricsOverview, MetricsFeedback } from "@/types/api";

interface KpiCardsProps {
  overview: MetricsOverview | null;
  feedback: MetricsFeedback | null;
}

interface KpiCardProps {
  label: string;
  value: string;
  target: string;
  met: boolean | null;
}

function KpiCard({ label, value, target, met }: KpiCardProps) {
  return (
    <Card>
      <div className="p-5 pb-[18px]">
        <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">{label}</p>
        <p className="mt-2 text-[28px] font-bold leading-none text-slate-100">{value}</p>
        <div className="mt-2 flex items-center gap-1.5">
          {met !== null && (
            <span className={`text-[11px] font-medium ${met ? "text-emerald-400" : "text-amber-400"}`}>
              {met ? "✓ On target" : "↑ Below target"}
            </span>
          )}
          <span className="text-[11px] text-slate-600">Target: {target}</span>
        </div>
      </div>
    </Card>
  );
}

export function KpiCards({ overview, feedback }: KpiCardsProps) {
  const totalFeedback = feedback?.total_feedback ?? 0;
  const falsePosCount =
    (feedback?.signal_breakdown?.false_positive ?? 0) +
    (feedback?.signal_breakdown?.dismissed ?? 0);
  const acceptedCount = feedback?.signal_breakdown?.accepted ?? 0;

  const falsePosPct =
    totalFeedback > 0 ? Math.round((falsePosCount / totalFeedback) * 100) : null;
  const acceptedPct =
    totalFeedback > 0 ? Math.round((acceptedCount / totalFeedback) * 100) : null;
  const avgCost = overview?.avg_cost_usd ?? null;
  const avgDurationS =
    overview?.avg_duration_ms != null ? overview.avg_duration_ms / 1000 : null;

  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <KpiCard
        label="Acceptance Rate"
        value={acceptedPct !== null ? `${acceptedPct}%` : "—"}
        target="≥75% precision proxy"
        met={acceptedPct !== null ? acceptedPct >= 75 : null}
      />
      <KpiCard
        label="False Positive Rate"
        value={falsePosPct !== null ? `${falsePosPct}%` : "—"}
        target="≤25%"
        met={falsePosPct !== null ? falsePosPct <= 25 : null}
      />
      <KpiCard
        label="Avg Cost / Review"
        value={formatCost(avgCost)}
        target="≤$0.15"
        met={avgCost !== null ? avgCost <= 0.15 : null}
      />
      <KpiCard
        label="Avg Review Time"
        value={avgDurationS !== null ? `${avgDurationS.toFixed(1)}s` : "—"}
        target="≤90s"
        met={avgDurationS !== null ? avgDurationS <= 90 : null}
      />
    </div>
  );
}
