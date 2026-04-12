"use client";

import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { RepositoryMetrics } from "@/types/api";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

interface TopReposProps {
  metrics: RepositoryMetrics[];
  loading: boolean;
}

export function TopRepos({ metrics, loading }: TopReposProps) {
  if (loading) {
    return (
      <Card>
        <div className="p-4">
          <h3 className="text-sm font-medium text-slate-400 mb-3">Top Repositories</h3>
          <Skeleton className="h-48 w-full rounded-lg" />
        </div>
      </Card>
    );
  }

  const sorted = [...metrics]
    .sort((a, b) => b.review_count - a.review_count)
    .slice(0, 5);

  if (sorted.length === 0) {
    return (
      <Card>
        <div className="flex h-64 items-center justify-center p-4">
          <p className="text-sm text-slate-500">No repository data yet</p>
        </div>
      </Card>
    );
  }

  const data = sorted.map((m) => ({
    name: m.github_repo,
    reviews: m.review_count,
    findings: m.total_findings,
  }));

  return (
    <Card>
      <div className="p-4">
        <h3 className="text-sm font-medium text-slate-400 mb-3">Top Repositories</h3>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={data} layout="vertical" margin={{ left: 10, right: 10 }}>
            <XAxis type="number" stroke="#475569" tick={{ fill: "#64748b", fontSize: 11 }} />
            <YAxis
              type="category"
              dataKey="name"
              stroke="#475569"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              width={100}
            />
            <Tooltip
              contentStyle={{ backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: 8 }}
              labelStyle={{ color: "#e2e8f0" }}
              itemStyle={{ color: "#94a3b8" }}
            />
            <Bar dataKey="reviews" fill="#6366f1" radius={[0, 4, 4, 0]} name="Reviews" />
            <Bar dataKey="findings" fill="#f59e0b" radius={[0, 4, 4, 0]} name="Findings" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
