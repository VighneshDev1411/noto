import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { MetricsFeedback } from "@/types/api";

const SIGNAL_LABELS: Record<string, string> = {
  accepted: "Accepted",
  fixed: "Fixed",
  dismissed: "Dismissed",
  false_positive: "False positive",
};

interface FeedbackChartProps {
  feedback: MetricsFeedback | null;
  loading: boolean;
}

export function FeedbackChart({ feedback, loading }: FeedbackChartProps) {
  const data = Object.entries(feedback?.signal_breakdown ?? {})
    .filter(([, v]) => v > 0)
    .sort((a, b) => b[1] - a[1]);
  const total = feedback?.total_feedback || 1;

  return (
    <Card className="flex flex-col gap-5 p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-[17px] font-medium text-ink">Feedback signals</h2>
        {feedback && (
          <span className="font-mono text-xs text-ink-muted">
            {feedback.total_feedback} total · {feedback.suppressed_patterns} suppressed
          </span>
        )}
      </div>
      {loading ? (
        <Skeleton className="h-40 w-full" />
      ) : data.length === 0 ? (
        <p className="rounded-2xl bg-bg py-10 text-center text-sm text-ink-muted">No feedback data yet</p>
      ) : (
        <ul className="flex flex-col gap-4">
          {data.map(([name, value]) => {
            const pct = Math.round((value / total) * 100);
            return (
              <li key={name} className="flex flex-col gap-2">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-sm text-ink">{SIGNAL_LABELS[name] ?? name}</span>
                  <span className="font-mono text-[13px] text-ink-2">
                    {value} · {pct}%
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-track">
                  <div className="h-full rounded-full bg-accent" style={{ width: `${pct}%` }} />
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}
