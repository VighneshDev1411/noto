"use client";

import {
  ComposedChart,
  Line,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { MetricsTrends } from "@/types/api";

interface TrendChartProps {
  trends: MetricsTrends | null;
  loading: boolean;
}

export function TrendChart({ trends, loading }: TrendChartProps) {
  const merged = new Map<string, { date: string; reviews: number; findings: number; cost: number }>();

  for (const point of trends?.reviews_per_day ?? []) {
    merged.set(point.date, {
      date: point.date,
      reviews: point.count,
      findings: 0,
      cost: point.cost ?? 0,
    });
  }
  for (const point of trends?.findings_per_day ?? []) {
    const existing = merged.get(point.date);
    if (existing) {
      existing.findings = point.count;
    } else {
      merged.set(point.date, { date: point.date, reviews: 0, findings: point.count, cost: 0 });
    }
  }
  const data = Array.from(merged.values()).sort((a, b) => a.date.localeCompare(b.date));

  return (
    <Card>
      <div className="flex items-center justify-between px-5 pt-4 pb-3 border-b border-slate-800">
        <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Trends — Last 30 Days</p>
        <div className="flex items-center gap-4">
          {[
            { color: "#6366f1", label: "Reviews" },
            { color: "#f59e0b", label: "Findings" },
            { color: "#10b981", label: "Cost" },
          ].map(({ color, label }) => (
            <div key={label} className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-[11px] text-slate-500">{label}</span>
            </div>
          ))}
        </div>
      </div>
      <div className="px-2 pb-4 pt-2">
        {loading ? (
          <Skeleton className="h-[220px] w-full" />
        ) : data.length === 0 ? (
          <div className="flex h-[220px] items-center justify-center text-sm text-slate-600">
            No data yet
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <ComposedChart data={data} margin={{ top: 4, right: 12, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
              <XAxis
                dataKey="date"
                tick={{ fill: "#475569", fontSize: 11 }}
                tickFormatter={(v: string) => v.slice(5)}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                yAxisId="left"
                tick={{ fill: "#475569", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                allowDecimals={false}
              />
              <YAxis
                yAxisId="right"
                orientation="right"
                tick={{ fill: "#475569", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v: number) => `$${v.toFixed(2)}`}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1e293b",
                  border: "1px solid #334155",
                  borderRadius: "8px",
                  fontSize: "12px",
                  color: "#e2e8f0",
                }}
                labelStyle={{ color: "#94a3b8" }}
                cursor={{ fill: "rgba(99,102,241,0.05)" }}
              />
              <Bar yAxisId="left" dataKey="reviews" name="Reviews" fill="#6366f1" opacity={0.8} radius={[2, 2, 0, 0]} />
              <Bar yAxisId="left" dataKey="findings" name="Findings" fill="#f59e0b" opacity={0.8} radius={[2, 2, 0, 0]} />
              <Line
                yAxisId="right"
                type="monotone"
                dataKey="cost"
                name="Cost ($)"
                stroke="#10b981"
                strokeWidth={2}
                dot={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>
    </Card>
  );
}
