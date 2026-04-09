"use client";

import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { MetricsFeedback } from "@/types/api";

const COLORS: Record<string, string> = {
  accepted: "#10b981",
  fixed: "#6366f1",
  dismissed: "#f59e0b",
  false_positive: "#ef4444",
};

interface FeedbackChartProps {
  feedback: MetricsFeedback | null;
  loading: boolean;
}

export function FeedbackChart({ feedback, loading }: FeedbackChartProps) {
  const data = Object.entries(feedback?.signal_breakdown ?? {}).map(([name, value]) => ({
    name,
    value,
  }));

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between">
          <CardTitle>Feedback Signals</CardTitle>
          {feedback && (
            <div className="text-right">
              <p className="text-xs text-slate-500">Suppressed patterns</p>
              <p className="text-lg font-bold text-amber-400">{feedback.suppressed_patterns}</p>
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent>
        {loading ? (
          <Skeleton className="h-48 w-full" />
        ) : data.length === 0 ? (
          <div className="flex h-48 items-center justify-center text-sm text-slate-600">
            No feedback data yet
          </div>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={192}>
              <PieChart>
                <Pie
                  data={data}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {data.map((entry, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={COLORS[entry.name] ?? "#6b7280"}
                    />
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
                <Legend
                  formatter={(value: string) =>
                    value.replace("_", " ").replace(/\b\w/g, (c) => c.toUpperCase())
                  }
                  wrapperStyle={{ fontSize: "12px", color: "#94a3b8" }}
                />
              </PieChart>
            </ResponsiveContainer>
            <p className="mt-2 text-center text-xs text-slate-500">
              Total feedback: {feedback?.total_feedback ?? 0}
            </p>
          </>
        )}
      </CardContent>
    </Card>
  );
}
