"use client";

import { BarChart, Bar, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { Skeleton } from "@/components/ui/skeleton";
import { ChartCard, ChartEmpty, ChartTooltip, SrTable, axisProps, gridProps } from "@/components/charts/chart-kit";
import type { TrendPoint } from "@/types/api";

interface ReviewChartProps {
  data: TrendPoint[];
  loading: boolean;
  className?: string;
}

export function ReviewChart({ data, loading, className }: ReviewChartProps) {
  const peak = data.reduce<TrendPoint | null>((best, p) => (!best || p.count > best.count ? p : best), null);
  const total = data.reduce((sum, p) => sum + p.count, 0);
  const note = peak && peak.count > 0 ? `peak ${peak.count} on ${peak.date.slice(5)}` : `last ${data.length || 30} days`;

  return (
    <ChartCard
      title="Reviews per day"
      note={loading ? undefined : note}
      summary={`Bar chart of reviews per day: ${total} reviews over ${data.length} days${peak ? `, peaking at ${peak.count}` : ""}.`}
      className={className}
    >
      {loading ? (
        <Skeleton className="h-[220px] w-full" />
      ) : data.length === 0 ? (
        <ChartEmpty height={220}>No review data yet</ChartEmpty>
      ) : (
        <>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data} margin={{ top: 4, right: 4, left: -24, bottom: 0 }} barCategoryGap="20%">
              <CartesianGrid {...gridProps} />
              <XAxis dataKey="date" {...axisProps} tickFormatter={(v: string) => v.slice(5)} minTickGap={16} />
              <YAxis {...axisProps} allowDecimals={false} />
              <Tooltip
                cursor={{ fill: "var(--bg)" }}
                content={<ChartTooltip formatLabel={(l) => l} />}
              />
              <Bar dataKey="count" name="Reviews" radius={[4, 4, 0, 0]} fill="var(--accent)" maxBarSize={36}>
                {data.map((p, i) => (
                  <Cell key={p.date} fillOpacity={i === data.length - 1 ? 1 : 0.7} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <SrTable caption="Reviews per day" rows={data.map((p) => [p.date, String(p.count)])} />
        </>
      )}
    </ChartCard>
  );
}
