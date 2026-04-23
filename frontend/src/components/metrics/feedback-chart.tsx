"use client";

import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from "recharts";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { MetricsFeedback } from "@/types/api";

const SIGNAL_COLORS: Record<string, string> = {
  accepted: "#10b981",
  fixed: "#6366f1",
  dismissed: "#f59e0b",
  false_positive: "#ef4444",
};

const SIGNAL_LABELS: Record<string, string> = {
  accepted: "Accepted",
  fixed: "Fixed",
  dismissed: "Dismissed",
  false_positive: "False Positive",
};

interface FeedbackChartProps {
  feedback: MetricsFeedback | null;
  loading: boolean;
}

export function FeedbackChart({ feedback, loading }: FeedbackChartProps) {
  const data = Object.entries(feedback?.signal_breakdown ?? {})
    .filter(([, v]) => v > 0)
    .map(([name, value]) => ({ name, value }));

  return (
    <Card>
      <div className="flex items-center justify-between px-5 pt-4 pb-3 border-b border-slate-800">
        <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Feedback Signals</p>
        {feedback && feedback.suppressed_patterns > 0 && (
          <div className="text-right">
            <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600">Suppressed</p>
            <p className="text-[13px] font-bold text-amber-400">{feedback.suppressed_patterns}</p>
          </div>
        )}
      </div>
      <div className="p-4">
        {loading ? (
          <Skeleton className="h-[180px] w-full" />
        ) : data.length === 0 ? (
          <div className="flex h-[180px] items-center justify-center text-sm text-slate-600">
            No feedback data yet
          </div>
        ) : (
          <div className="flex items-center gap-4">
            <ResponsiveContainer width={160} height={160}>
              <PieChart>
                <Pie
                  data={data}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={75}
                  paddingAngle={3}
                  dataKey="value"
                  strokeWidth={0}
                >
                  {data.map((entry, i) => (
                    <Cell key={i} fill={SIGNAL_COLORS[entry.name] ?? "#6b7280"} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1e293b",
                    border: "1px solid #334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                    color: "#e2e8f0",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="flex-1 space-y-2">
              {data.map((entry) => {
                const total = feedback?.total_feedback ?? 1;
                const pct = Math.round((entry.value / total) * 100);
                return (
                  <div key={entry.name} className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2 w-2 rounded-full shrink-0"
                        style={{ backgroundColor: SIGNAL_COLORS[entry.name] ?? "#6b7280" }}
                      />
                      <span className="text-[12px] text-slate-400">
                        {SIGNAL_LABELS[entry.name] ?? entry.name}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="text-[12px] tabular-nums text-slate-500">{entry.value}</span>
                      <span className="w-8 text-right text-[11px] tabular-nums text-slate-600">{pct}%</span>
                    </div>
                  </div>
                );
              })}
              <p className="pt-1 text-[11px] text-slate-600">Total: {feedback?.total_feedback ?? 0}</p>
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}
