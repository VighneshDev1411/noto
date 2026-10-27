"use client";

import { useRouter } from "next/navigation";
import Link from "next/link";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/reviews/status-badge";
import { formatCost, formatDuration, formatRelative, reviewTitle } from "@/lib/utils";
import type { ReviewResponse } from "@/types/api";

export const th = "px-4 py-3 text-left font-mono text-[11px] font-normal uppercase tracking-[0.08em] text-ink-muted first:pl-6 last:pr-6";
export const td = "px-4 py-4 align-middle first:pl-6 last:pr-6";

function findingsSummary(review: ReviewResponse): string {
  const total = review.comments.length;
  const critical = review.comments.filter((c) => c.severity.toLowerCase() === "critical").length;
  return critical > 0 ? `${total} · ${critical} critical` : String(total);
}

export function ReviewRows({ reviews, loading, skeletonRows = 5 }: { reviews: ReviewResponse[]; loading: boolean; skeletonRows?: number }) {
  const router = useRouter();

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[720px] border-collapse text-sm">
        <thead>
          <tr className="border-b border-grid">
            <th scope="col" className={th}>Pull request</th>
            <th scope="col" className={th}>Status</th>
            <th scope="col" className={th}>Findings</th>
            <th scope="col" className={th}>Cost</th>
            <th scope="col" className={th}>Time</th>
            <th scope="col" className={`${th} text-right`}>Created</th>
          </tr>
        </thead>
        <tbody>
          {loading
            ? Array.from({ length: skeletonRows }).map((_, i) => (
                <tr key={i} className="border-b border-grid last:border-0">
                  <td className={td} colSpan={6}>
                    <Skeleton className="h-6 rounded-lg" />
                  </td>
                </tr>
              ))
            : reviews.map((review) => {
                const href = `/dashboard/reviews/${review.id}`;
                return (
                  <tr
                    key={review.id}
                    onClick={() => router.push(href)}
                    className="cursor-pointer border-b border-grid transition-colors duration-200 last:border-0 hover:bg-surface-muted"
                  >
                    <td className={`${td} max-w-[360px]`}>
                      <Link href={href} onClick={(e) => e.stopPropagation()} className="block rounded">
                        <span className="block truncate font-medium text-ink">{reviewTitle(review.summary, review.pr_number)}</span>
                        <span className="font-mono text-xs text-ink-muted">PR #{review.pr_number}</span>
                      </Link>
                    </td>
                    <td className={td}>
                      <StatusBadge status={review.status} />
                    </td>
                    <td className={`${td} font-mono text-[13px] text-ink-2`}>{findingsSummary(review)}</td>
                    <td className={`${td} font-mono text-[13px] text-ink-2`}>{formatCost(review.cost_usd)}</td>
                    <td className={`${td} font-mono text-[13px] text-ink-2`}>{formatDuration(review.duration_ms)}</td>
                    <td className={`${td} whitespace-nowrap text-right font-mono text-xs text-ink-muted`}>
                      <time dateTime={review.created_at}>{formatRelative(review.created_at)}</time>
                    </td>
                  </tr>
                );
              })}
        </tbody>
      </table>
    </div>
  );
}
