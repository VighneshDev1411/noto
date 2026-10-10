"use client";

import { BarChart, Bar, Cell, LineChart, Line, LabelList, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { Skeleton } from "@/components/ui/skeleton";
import { ChartCard, ChartEmpty, ChartTooltip, SrTable, axisProps, gridProps, lineProps } from "@/components/charts/chart-kit";
import type { MetricsTrends, TrendPoint } from "@/types/api";

interface TrendChartProps {
  trends: MetricsTrends | null;
  loading: boolean;
}

function sum(points: TrendPoint[], key: "count" | "cost"): number {
  return points.reduce((acc, p) => acc + (p[key] ?? 0), 0);
}

export function TrendChart({ trends, loading }: TrendChartProps) {
  const findings = trends?.findings_per_day ?? [];
  const cost = (trends?.reviews_per_day ?? []).map((p) => ({ date: p.date, cost: p.cost ?? 0 }));
  const lastIndex = cost.length - 1;

  return (
    <div className="flex flex-wrap gap-5">
      <ChartCard
        title="Findings per day"
        note={loading ? undefined : `${sum(findings, "count")} in 30 days`}
        summary={`Bar chart of findings per day over the last 30 days, ${sum(findings, "count")} in total.`}
        className="flex-[1_1_420px]"
      >
        {loading ? (
          <Skeleton className="h-[220px] w-full" />
        ) : findings.length === 0 ? (
          <ChartEmpty height={220}>No data yet</ChartEmpty>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={findings} margin={{ top: 4, right: 4, left: -24, bottom: 0 }} barCategoryGap="20%">
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="date" {...axisProps} tickFormatter={(v: string) => v.slice(5)} minTickGap={16} />
                <YAxis {...axisProps} allowDecimals={false} />
                <Tooltip cursor={{ fill: "var(--bg)" }} content={<ChartTooltip />} />
                <Bar dataKey="count" name="Findings" fill="var(--accent)" radius={[4, 4, 0, 0]} maxBarSize={36}>
                  {findings.map((p, i) => (
                    <Cell key={p.date} fillOpacity={i === findings.length - 1 ? 1 : 0.7} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
            <SrTable caption="Findings per day" rows={findings.map((p) => [p.date, String(p.count)])} />
          </>
        )}
      </ChartCard>

      <ChartCard
        title="Cost per day"
        note={loading ? undefined : `$${sum(trends?.reviews_per_day ?? [], "cost").toFixed(2)} in 30 days`}
        summary="Line chart of Claude API cost per day over the last 30 days."
        className="flex-[1_1_420px]"
      >
        {loading ? (
          <Skeleton className="h-[220px] w-full" />
        ) : cost.length === 0 ? (
          <ChartEmpty height={220}>No data yet</ChartEmpty>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={cost} margin={{ top: 20, right: 28, left: 0, bottom: 0 }}>
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="date" {...axisProps} tickFormatter={(v: string) => v.slice(5)} minTickGap={16} />
                <YAxis {...axisProps} width={56} allowDecimals tickFormatter={(v: number) => `$${v.toFixed(3)}`} />
                <Tooltip
                  cursor={{ stroke: "var(--line-strong)", strokeWidth: 1 }}
                  content={<ChartTooltip formatValue={(v) => `$${v.toFixed(4)}`} />}
                />
                <Line type="monotone" dataKey="cost" name="Cost" {...lineProps} dot={{ ...lineProps.dot, r: 3 }}>
                  <LabelList
                    dataKey="cost"
                    content={({ x, y, index, value }) =>
                      index === lastIndex ? (
                        <text x={Number(x)} y={Number(y) - 10} textAnchor="middle" fill="var(--ink)" fontSize={12} fontFamily="var(--font-geist-mono)">
                          ${Number(value).toFixed(2)}
                        </text>
                      ) : null
                    }
                  />
                </Line>
              </LineChart>
            </ResponsiveContainer>
            <SrTable caption="Cost per day" rows={cost.map((p) => [p.date, `$${p.cost.toFixed(4)}`])} />
          </>
        )}
      </ChartCard>
    </div>
  );
}
