"use client";

import Link from "next/link";
import { useState } from "react";
import { StatusBadge } from "./status-badge";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate, formatCost, formatDuration } from "@/lib/utils";
import type { ReviewResponse } from "@/types/api";

interface ReviewTableProps {
  reviews: ReviewResponse[];
  loading: boolean;
}

export function ReviewTable({ reviews, loading }: ReviewTableProps) {
  const [statusFilter, setStatusFilter] = useState("all");

  const filtered =
    statusFilter === "all"
      ? reviews
      : reviews.filter((r) => r.status === statusFilter);

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <Select
          id="status-filter"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="w-40"
        >
          <option value="all">All statuses</option>
          <option value="completed">Completed</option>
          <option value="failed">Failed</option>
          <option value="running">Running</option>
          <option value="pending">Pending</option>
        </Select>
        <span className="text-sm text-slate-500">
          {filtered.length} review{filtered.length !== 1 ? "s" : ""}
        </span>
      </div>

      <div className="rounded-xl border border-slate-800 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-800 bg-slate-900/50">
              <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-slate-500">PR</th>
              <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-slate-500">Summary</th>
              <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-slate-500">Status</th>
              <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-slate-500">Findings</th>
              <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-slate-500">Cost</th>
              <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-slate-500">Duration</th>
              <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-slate-500">Date</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/50 bg-slate-900">
            {loading
              ? Array.from({ length: 8 }).map((_, i) => (
                  <tr key={i}>
                    {Array.from({ length: 7 }).map((__, j) => (
                      <td key={j} className="px-4 py-3">
                        <Skeleton className="h-4 w-full" />
                      </td>
                    ))}
                  </tr>
                ))
              : filtered.map((review) => (
                  <tr
                    key={review.id}
                    className="transition-colors hover:bg-slate-800/30"
                  >
                    <td className="px-4 py-3 font-mono text-slate-400">
                      #{review.pr_number}
                    </td>
                    <td className="max-w-xs px-4 py-3">
                      <Link
                        href={`/dashboard/reviews/${review.id}`}
                        className="truncate block text-slate-300 hover:text-indigo-400 transition-colors"
                      >
                        {review.summary ?? "—"}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={review.status} />
                    </td>
                    <td className="px-4 py-3 text-slate-400">
                      {review.comments.length}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">
                      {formatCost(review.cost_usd)}
                    </td>
                    <td className="px-4 py-3 text-slate-400">
                      {formatDuration(review.duration_ms)}
                    </td>
                    <td className="px-4 py-3 text-slate-500 text-xs">
                      {formatDate(review.created_at)}
                    </td>
                  </tr>
                ))}
          </tbody>
        </table>
        {!loading && filtered.length === 0 && (
          <div className="flex items-center justify-center py-12 text-slate-600 text-sm">
            No reviews found
          </div>
        )}
      </div>
    </div>
  );
}
