import Link from "next/link";
import { Card } from "@/components/ui/card";
import { Icon } from "@/components/ui/icon";
import { ReviewRows } from "@/components/reviews/review-rows";
import type { ReviewResponse } from "@/types/api";

interface RecentReviewsProps {
  reviews: ReviewResponse[];
  loading: boolean;
}

export function RecentReviews({ reviews, loading }: RecentReviewsProps) {
  return (
    <Card className="overflow-hidden">
      <div className="flex items-center justify-between gap-3 px-6 pt-6 pb-3">
        <h2 className="text-[17px] font-medium text-ink">Recent reviews</h2>
        <Link
          href="/dashboard/reviews"
          className="inline-flex items-center gap-1 rounded text-sm font-medium text-accent hover:text-accent-hover"
        >
          View all
          <Icon name="arrowRight" size={14} />
        </Link>
      </div>
      {!loading && reviews.length === 0 ? (
        <div className="mx-6 mb-6 flex flex-col items-center gap-1 rounded-2xl bg-bg py-12 text-center">
          <p className="font-medium text-ink">No reviews yet</p>
          <p className="text-sm text-ink-2">Reviews appear here when pull requests are opened.</p>
        </div>
      ) : (
        <ReviewRows reviews={reviews.slice(0, 5)} loading={loading} />
      )}
    </Card>
  );
}
