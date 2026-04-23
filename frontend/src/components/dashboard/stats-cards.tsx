import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { formatCost, formatDuration } from "@/lib/utils";
import type { MetricsOverview } from "@/types/api";

interface StatsCardsProps {
  data: MetricsOverview | null;
  loading: boolean;
}

interface StatCardProps {
  label: string;
  value: string;
  sub?: string;
  icon: React.ReactNode;
  accent: string;
  iconColor: string;
}

function StatCard({ label, value, sub, icon, accent, iconColor }: StatCardProps) {
  return (
    <Card>
      <div className="flex items-start justify-between p-5 pb-[18px]">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">{label}</p>
          <p className="mt-2 text-[26px] font-bold leading-none text-slate-100">{value}</p>
          {sub && <p className="mt-1 text-[11px] text-slate-500">{sub}</p>}
        </div>
        <div className={`flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg ${accent} ${iconColor}`}>
          {icon}
        </div>
      </div>
    </Card>
  );
}

export function StatsCards({ data, loading }: StatsCardsProps) {
  if (loading) {
    return (
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Card key={i}>
            <div className="p-5">
              <Skeleton className="h-3 w-24" />
              <Skeleton className="mt-3 h-7 w-16" />
              <Skeleton className="mt-2 h-3 w-20" />
            </div>
          </Card>
        ))}
      </div>
    );
  }

  const total = data?.total_reviews ?? 0;
  const avgCost = formatCost(data?.avg_cost_usd ?? null);
  const avgDuration = formatDuration(data?.avg_duration_ms ?? null);
  const findings = data?.total_findings ?? 0;
  const completed = data?.status_breakdown?.completed ?? 0;
  const successRate = total > 0 ? Math.round((completed / total) * 100) : 0;

  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatCard
        label="Total Reviews"
        value={String(total)}
        sub={`${successRate}% success rate`}
        accent="bg-indigo-500/20"
        iconColor="text-indigo-400"
        icon={
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
          </svg>
        }
      />
      <StatCard
        label="Avg Cost / Review"
        value={avgCost}
        sub="Claude API usage"
        accent="bg-emerald-500/20"
        iconColor="text-emerald-400"
        icon={
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        }
      />
      <StatCard
        label="Avg Duration"
        value={avgDuration}
        sub="Webhook to review posted"
        accent="bg-amber-500/20"
        iconColor="text-amber-400"
        icon={
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        }
      />
      <StatCard
        label="Total Findings"
        value={String(findings)}
        sub="Across all reviews"
        accent="bg-red-500/20"
        iconColor="text-red-400"
        icon={
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        }
      />
    </div>
  );
}
