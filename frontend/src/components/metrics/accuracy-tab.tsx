"use client";

import { useEffect, useState } from "react";
import { LineChart, Line, LabelList, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { StatTile } from "@/components/ui/stat-tile";
import { MonoLabel } from "@/components/ui/mono-label";
import { ChartCard, ChartEmpty, ChartTooltip, SrTable, axisProps, gridProps, lineProps } from "@/components/charts/chart-kit";
import { api } from "@/lib/api";
import type { AccuracyMetrics, MetricsFeedback } from "@/types/api";

export function AccuracyTab({ feedback }: { feedback?: MetricsFeedback | null }) {
  const [data, setData] = useState<AccuracyMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<AccuracyMetrics>("/metrics/accuracy")
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <>
        <div className="flex flex-wrap gap-4">
          <Skeleton className="h-[200px] flex-[1_1_320px] rounded-3xl" />
          <Skeleton className="h-[200px] flex-[2_1_480px] rounded-3xl" />
        </div>
        <Skeleton className="h-72 w-full rounded-3xl" />
      </>
    );
  }

  if (!data) {
    return (
      <p className="rounded-2xl bg-critical-bg px-4 py-3 text-sm text-critical-ink" role="alert">
        Failed to load accuracy data
      </p>
    );
  }

  const acceptance = Math.round(data.overall_acceptance_rate * 100);
  const trendData = data.trend.map((p) => ({
    week: p.week_start,
    rate: Math.round(p.acceptance_rate * 100),
  }));
  const lastIndex = trendData.length - 1;
  const categories = data.by_category.map((c) => ({ ...c, rate: Math.round(c.acceptance_rate * 100) }));

  return (
    <>
      <div className="flex flex-wrap gap-4">
        <Card className="flex flex-[1_1_320px] flex-col gap-3 p-7">
          <MonoLabel>Acceptance rate</MonoLabel>
          <span className="text-[64px] font-medium leading-none tracking-[-0.04em] text-ink">
            {acceptance}
            <span className="font-serif font-normal italic text-accent">%</span>
          </span>
          <p className="text-sm text-ink-2">Share of rated findings that reviewers accepted or fixed.</p>
        </Card>
        <div className="grid flex-[2_1_480px] grid-cols-[repeat(auto-fit,minmax(170px,1fr))] gap-4">
          <StatTile
            label="False positives"
            value={<span className="font-mono">{Math.round(data.overall_false_positive_rate * 100)}%</span>}
            sub="Of rated findings"
          />
          <StatTile
            label="Feedback signals"
            value={<span className="font-mono">{feedback?.total_feedback ?? "—"}</span>}
            sub="Replies and reactions"
          />
          <StatTile
            label="Patterns suppressed"
            value={<span className="font-mono">{feedback?.suppressed_patterns ?? "—"}</span>}
            sub="Learned from feedback"
          />
        </div>
      </div>

      <div className="flex flex-wrap gap-5">
        <ChartCard
          title="Weekly acceptance rate"
          note={trendData.length > 0 ? `${trendData.length} weeks` : undefined}
          summary={`Line chart of weekly acceptance rate${trendData.length > 0 ? `, latest ${trendData[lastIndex].rate}%` : ""}.`}
          className="flex-[3_1_480px]"
        >
          {trendData.length === 0 ? (
            <ChartEmpty height={220}>No feedback yet</ChartEmpty>
          ) : (
            <>
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={trendData} margin={{ top: 20, right: 28, left: -16, bottom: 0 }}>
                  <CartesianGrid {...gridProps} />
                  <XAxis dataKey="week" {...axisProps} tickFormatter={(v: string) => v.slice(5)} />
                  <YAxis {...axisProps} domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} />
                  <Tooltip
                    cursor={{ stroke: "var(--line-strong)", strokeWidth: 1 }}
                    content={<ChartTooltip formatValue={(v) => `${v}%`} />}
                  />
                  <Line type="monotone" dataKey="rate" name="Acceptance" {...lineProps}>
                    <LabelList
                      dataKey="rate"
                      content={({ x, y, index, value }) =>
                        index === lastIndex ? (
                          <text x={Number(x)} y={Number(y) - 12} textAnchor="middle" fill="var(--ink)" fontSize={12} fontFamily="var(--font-geist-mono)">
                            {value}%
                          </text>
                        ) : null
                      }
                    />
                  </Line>
                </LineChart>
              </ResponsiveContainer>
              <SrTable caption="Weekly acceptance rate" rows={trendData.map((p) => [p.week, `${p.rate}%`])} />
            </>
          )}
        </ChartCard>

        <Card className="flex flex-[2_1_320px] flex-col gap-5 p-6">
          <h2 className="text-[17px] font-medium text-ink">Acceptance by category</h2>
          {categories.length === 0 ? (
            <p className="rounded-2xl bg-bg py-10 text-center text-sm text-ink-muted">No categories rated yet</p>
          ) : (
            <ul className="flex flex-col gap-4">
              {categories.map((c) => (
                <li key={c.category} className="flex flex-col gap-2">
                  <div className="flex items-baseline justify-between gap-3">
                    <span className="text-sm capitalize text-ink">{c.category}</span>
                    <span className="font-mono text-[13px] text-ink-2">
                      {c.rate}% · {c.total} rated
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-track">
                    <div className="h-full rounded-full bg-accent" style={{ width: `${c.rate}%` }} />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      {data.top_false_positive_patterns.length > 0 && (
        <Card className="flex flex-col p-6 pb-2">
          <h2 className="pb-3 text-[17px] font-medium text-ink">Top false-positive patterns</h2>
          <ul>
            {data.top_false_positive_patterns.map((fp, i) => (
              <li key={i} className="flex flex-wrap items-center gap-3 border-t border-track py-4">
                <p className="min-w-0 flex-1 text-sm text-ink">{fp.pattern_text}</p>
                <Badge className="capitalize">{fp.category}</Badge>
                <span className="font-mono text-[13px] text-ink-2">×{fp.count}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </>
  );
}
