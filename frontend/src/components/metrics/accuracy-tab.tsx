"use client";

import { useEffect, useState } from "react";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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
        <Card>
          <CardContent className="pt-5 text-center">
            <p className="text-xs text-slate-500">Acceptance Rate</p>
            <p className="mt-1 text-3xl font-bold text-emerald-400">
              {Math.round(data.overall_acceptance_rate * 100)}%
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-5 text-center">
            <p className="text-xs text-slate-500">False Positive Rate</p>
            <p className="mt-1 text-3xl font-bold text-red-400">
              {Math.round(data.overall_false_positive_rate * 100)}%
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-5 text-center">
            <p className="text-xs text-slate-500">Categories Tracked</p>
            <p className="mt-1 text-3xl font-bold text-slate-200">
              {data.by_category.length}
            </p>
          </CardContent>
        </Card>
      </div>

      {trendData.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Acceptance Rate Trend</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="week" stroke="#64748b" tick={{ fontSize: 11 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 11 }} domain={[0, 100]} unit="%" />
                <Tooltip
                  contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }}
                  labelStyle={{ color: "#94a3b8" }}
                />
                <Area
                  type="monotone"
                  dataKey="rate"
                  stroke="#10b981"
                  fill="#10b981"
                  fillOpacity={0.15}
                  name="Acceptance %"
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      {categoryData.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Accuracy by Category</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={categoryData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis type="number" stroke="#64748b" tick={{ fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="name"
                  stroke="#64748b"
                  tick={{ fontSize: 11 }}
                  width={90}
                />
                <Tooltip
                  contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }}
                  labelStyle={{ color: "#94a3b8" }}
                />
                <Bar dataKey="accepted" fill="#10b981" name="Accepted" stackId="a" />
                <Bar dataKey="false_positive" fill="#ef4444" name="False Positive" stackId="a" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      {data.top_false_positive_patterns.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Top False Positive Patterns</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {data.top_false_positive_patterns.map((fp, i) => (
                <div
                  key={i}
                  className="flex items-start justify-between gap-3 rounded-md border border-slate-800 bg-slate-900/50 p-3"
                >
                  <div className="min-w-0 flex-1">
                    <p className="text-xs text-slate-400 truncate">{fp.pattern_text}</p>
                    <p className="mt-0.5 text-[10px] text-slate-600">{fp.category}</p>
                  </div>
                  <span className="shrink-0 rounded bg-red-900/30 px-2 py-0.5 text-xs font-medium text-red-400">
                    {fp.count}x
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
