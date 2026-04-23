"use client";

import { useEffect, useState } from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import type { AccuracyMetrics } from "@/types/api";

export function AccuracyTab() {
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
      <div className="space-y-4">
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  if (!data) {
    return <p className="text-sm text-slate-500">Failed to load accuracy data</p>;
  }

  const trendData = data.trend.map((p) => ({
    week: p.week_start,
    rate: Math.round(p.acceptance_rate * 100),
    feedback: p.total_feedback,
  }));

  const categoryData = data.by_category.map((c) => ({
    name: c.category,
    accepted: c.accepted,
    false_positive: c.false_positive,
    rate: Math.round(c.acceptance_rate * 100),
  }));

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[
          { label: "Acceptance Rate", value: `${Math.round(data.overall_acceptance_rate * 100)}%`, color: "text-emerald-400" },
          { label: "False Positive Rate", value: `${Math.round(data.overall_false_positive_rate * 100)}%`, color: "text-red-400" },
          { label: "Categories Tracked", value: String(data.by_category.length), color: "text-slate-200" },
        ].map(({ label, value, color }) => (
          <Card key={label}>
            <div className="p-5 pb-[18px] text-center">
              <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">{label}</p>
              <p className={`mt-2 text-[28px] font-bold leading-none ${color}`}>{value}</p>
            </div>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {trendData.length > 0 && (
          <Card>
            <div className="px-5 pt-4 pb-3 border-b border-slate-800">
              <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Acceptance Rate Trend</p>
            </div>
            <div className="p-4">
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={trendData} margin={{ top: 4, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                  <XAxis dataKey="week" stroke="#475569" tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis stroke="#475569" tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} domain={[0, 100]} unit="%" />
                  <Tooltip
                    contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, fontSize: 12, color: "#e2e8f0" }}
                    labelStyle={{ color: "#94a3b8" }}
                    itemStyle={{ color: "#10b981" }}
                  />
                  <Area
                    type="monotone"
                    dataKey="rate"
                    stroke="#10b981"
                    strokeWidth={2}
                    fill="#10b981"
                    fillOpacity={0.12}
                    name="Acceptance %"
                    dot={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Card>
        )}

        {categoryData.length > 0 && (
          <Card>
            <div className="px-5 pt-4 pb-3 border-b border-slate-800">
              <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Accuracy by Category</p>
            </div>
            <div className="divide-y divide-slate-800/50">
              <div className="grid grid-cols-[1fr_auto_auto_auto] gap-x-4 px-5 py-2 border-b border-slate-800/60">
                <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600">Category</p>
                <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600">Accepted</p>
                <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600">FP</p>
                <p className="text-[10px] uppercase tracking-[0.06em] text-slate-600 w-20 text-right">Rate</p>
              </div>
              {categoryData.map((c) => {
                const color = c.rate >= 80 ? "bg-emerald-500" : c.rate >= 50 ? "bg-amber-500" : "bg-red-500";
                return (
                  <div key={c.name} className="grid grid-cols-[1fr_auto_auto_auto] gap-x-4 items-center px-5 py-[10px]">
                    <p className="text-[13px] text-slate-300 capitalize">{c.name}</p>
                    <p className="text-[13px] tabular-nums text-emerald-400">{c.accepted}</p>
                    <p className="text-[13px] tabular-nums text-red-400">{c.false_positive}</p>
                    <div className="flex items-center justify-end gap-2 w-20">
                      <div className="h-1 w-10 rounded-full bg-slate-800 overflow-hidden">
                        <div className={`h-full rounded-full ${color}`} style={{ width: `${c.rate}%` }} />
                      </div>
                      <span className="text-[11px] tabular-nums text-slate-400">{c.rate}%</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>
        )}
      </div>

      {data.top_false_positive_patterns.length > 0 && (
        <Card>
          <div className="px-5 pt-4 pb-3 border-b border-slate-800">
            <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Top False Positive Patterns</p>
          </div>
          <div className="divide-y divide-slate-800/50">
            {data.top_false_positive_patterns.map((fp, i) => (
              <div key={i} className="flex items-start justify-between gap-3 px-5 py-3">
                <div className="min-w-0 flex-1">
                  <p className="text-[13px] text-slate-400 truncate">{fp.pattern_text}</p>
                  <p className="mt-0.5 text-[11px] text-slate-600">{fp.category}</p>
                </div>
                <span className="shrink-0 rounded bg-red-900/30 px-2 py-0.5 text-[11px] font-medium text-red-400">
                  {fp.count}x
                </span>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
