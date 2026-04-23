"use client";

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { TrendPoint } from "@/types/api";

interface ReviewChartProps {
  data: TrendPoint[];
  loading: boolean;
}

export function ReviewChart({ data, loading }: ReviewChartProps) {
  const days = data.length > 0 ? data.length : 30;

  return (
    <Card>
      <div className="flex items-center justify-between px-5 pt-4 pb-3">
        <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Reviews per Day</p>
        <p className="text-[11px] text-slate-600">Last {days} days</p>
      </div>
      <div className="px-2 pb-4">
        {loading ? (
          <Skeleton className="h-[180px] w-full" />
        ) : data.length === 0 ? (
          <div className="flex h-[180px] items-center justify-center text-sm text-slate-600">
            No review data yet
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={data} margin={{ top: 4, right: 12, left: -12, bottom: 0 }}>
              <defs>
                <linearGradient id="reviewGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
              <XAxis
                dataKey="date"
                tick={{ fill: "#475569", fontSize: 11 }}
                tickFormatter={(v: string) => v.slice(5)}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tick={{ fill: "#475569", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                allowDecimals={false}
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
                itemStyle={{ color: "#818cf8" }}
                cursor={{ stroke: "#334155" }}
              />
              <Area
                type="monotone"
                dataKey="count"
                name="Reviews"
                stroke="#6366f1"
                strokeWidth={2}
                fill="url(#reviewGrad)"
                dot={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </Card>
  );
}
