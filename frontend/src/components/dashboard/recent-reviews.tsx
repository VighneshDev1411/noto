import Link from "next/link";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/reviews/status-badge";
import { formatDate } from "@/lib/utils";
import type { ReviewResponse } from "@/types/api";

interface RecentReviewsProps {
  reviews: ReviewResponse[];
  loading: boolean;
}

export function RecentReviews({ reviews, loading }: RecentReviewsProps) {
  return (
    <Card>
      <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
        <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-slate-500">Recent Reviews</p>
        <Link href="/dashboard/reviews" className="text-[11px] text-indigo-400 hover:text-indigo-300">
          View all →
        </Link>
      </div>
      {loading ? (
        <div className="divide-y divide-slate-800">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="flex items-center justify-between px-5 py-3">
              <div className="flex items-center gap-3">
                <Skeleton className="h-4 w-10" />
                <Skeleton className="h-4 w-32" />
              </div>
              <Skeleton className="h-5 w-20" />
            </div>
          ))}
        </div>
      ) : reviews.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-12 text-slate-500">
          <svg className="mb-2 h-8 w-8 text-slate-700" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
          </svg>
          <p className="text-sm">No reviews yet</p>
          <p className="text-xs text-slate-600">Reviews appear here when PRs are opened</p>
        </div>
      ) : (
        <div className="divide-y divide-slate-800/50">
          {reviews.slice(0, 5).map((review) => (
            <Link
              key={review.id}
              href={`/dashboard/reviews/${review.id}`}
              className="flex items-center justify-between px-5 py-3 transition-colors hover:bg-[#1e293b]"
            >
              <div className="flex items-center gap-3 min-w-0">
                <span className="font-mono text-[13px] font-bold text-slate-300 shrink-0">
                  #{review.pr_number}
                </span>
                <div className="min-w-0">
                  <p className="truncate text-[13px] text-slate-300">{review.summary ?? `PR #${review.pr_number}`}</p>
                </div>
              </div>
              <div className="flex items-center gap-3 shrink-0 ml-4">
                <span className="text-[11px] text-slate-600">{formatDate(review.created_at)}</span>
                <StatusBadge status={review.status} />
              </div>
            </Link>
          ))}
        </div>
      )}
    </Card>
  );
}
