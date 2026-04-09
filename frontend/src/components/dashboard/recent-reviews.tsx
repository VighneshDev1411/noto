import Link from "next/link";
import { Card, CardHeader, CardContent, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/reviews/status-badge";
import { formatDate, formatCost } from "@/lib/utils";
import type { ReviewResponse } from "@/types/api";

interface RecentReviewsProps {
  reviews: ReviewResponse[];
  loading: boolean;
}

export function RecentReviews({ reviews, loading }: RecentReviewsProps) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>Recent Reviews</CardTitle>
        <Link
          href="/dashboard/reviews"
          className="text-xs text-indigo-400 hover:text-indigo-300"
        >
          View all →
        </Link>
      </CardHeader>
      <CardContent className="p-0">
        {loading ? (
          <div className="divide-y divide-slate-800">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="flex items-center gap-4 px-6 py-3">
                <Skeleton className="h-4 w-12" />
                <Skeleton className="h-4 w-40 flex-1" />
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
                className="flex items-center gap-4 px-6 py-3 transition-colors hover:bg-slate-800/30"
              >
                <span className="w-10 font-mono text-sm text-slate-400">
                  #{review.pr_number}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="truncate text-sm text-slate-300">
                    {review.summary ?? "No summary"}
                  </p>
                  <p className="text-xs text-slate-600">{formatDate(review.created_at)}</p>
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  <span className="text-xs text-slate-500">{formatCost(review.cost_usd)}</span>
                  <StatusBadge status={review.status} />
                </div>
              </Link>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
