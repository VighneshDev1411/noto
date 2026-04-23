"use client";

import Link from "next/link";
import { StatusBadge } from "./status-badge";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate, formatCost, formatDuration } from "@/lib/utils";
import type { ReviewResponse } from "@/types/api";

const STATUS_FILTERS = ["all", "completed", "running", "pending", "failed"] as const;
type StatusFilter = (typeof STATUS_FILTERS)[number];

interface ReviewTableProps {
  reviews: ReviewResponse[];
  loading: boolean;
  statusFilter: StatusFilter;
  onStatusFilter?: (v: StatusFilter) => void;
}

export function ReviewTable({ reviews, loading, statusFilter }: ReviewTableProps) {
  const filtered =
    statusFilter === "all"
      ? reviews
      : reviews.filter((r) => r.status === statusFilter);

  return (
    <div className="rounded-xl border border-slate-800 overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-800 bg-slate-900/60">
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">PR</th>
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Summary</th>
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Status</th>
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Findings</th>
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Cost</th>
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Duration</th>
            <th className="px-4 py-3 text-left text-[10px] font-medium uppercase tracking-[0.06em] text-slate-600">Date</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/50 bg-slate-900/80">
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
                <tr key={review.id} className="transition-colors hover:bg-[#1e293b]">
                  <td className="px-4 py-3 font-mono text-[13px] font-bold text-slate-300">
                    #{review.pr_number}
                  </td>
                  <td className="max-w-xs px-4 py-3">
                    <Link
                      href={`/dashboard/reviews/${review.id}`}
                      className="truncate block text-[13px] text-slate-300 hover:text-indigo-400 transition-colors"
                    >
                      {review.summary ?? "—"}
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={review.status} />
                  </td>
                  <td className="px-4 py-3 text-[13px] tabular-nums text-slate-400">
                    {review.comments.length}
                  </td>
                  <td className="px-4 py-3 font-mono text-[13px] text-slate-400">
                    {formatCost(review.cost_usd)}
                  </td>
                  <td className="px-4 py-3 text-[13px] text-slate-400">
                    {formatDuration(review.duration_ms)}
                  </td>
                  <td className="px-4 py-3 text-[11px] text-slate-500">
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
  );
}

export { STATUS_FILTERS };
export type { StatusFilter };
