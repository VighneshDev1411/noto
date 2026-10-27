"use client";

import { Card } from "@/components/ui/card";
import { ReviewRows } from "@/components/reviews/review-rows";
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
  const filtered = statusFilter === "all" ? reviews : reviews.filter((r) => r.status === statusFilter);

  return (
    <Card className="overflow-hidden pt-2">
      {!loading && filtered.length === 0 ? (
        <div className="m-6 flex flex-col items-center gap-1 rounded-2xl bg-bg py-12 text-center">
          <p className="font-medium text-ink">No reviews found</p>
          <p className="text-sm text-ink-2">Try a different status filter.</p>
        </div>
      ) : (
        <ReviewRows reviews={filtered} loading={loading} skeletonRows={8} />
      )}
    </Card>
  );
}

export { STATUS_FILTERS };
export type { StatusFilter };
