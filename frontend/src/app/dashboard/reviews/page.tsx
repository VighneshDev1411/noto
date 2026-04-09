"use client";

import { useCallback, useEffect, useState } from "react";
import { Topbar } from "@/components/layout/topbar";
import { ReviewTable } from "@/components/reviews/review-table";
import { api } from "@/lib/api";
import type { ReviewResponse } from "@/types/api";

export default function ReviewsPage() {
  const [reviews, setReviews] = useState<ReviewResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchReviews = useCallback(async () => {
    try {
      const data = await api.get<ReviewResponse[]>("/reviews?limit=100");
      setReviews(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchReviews();
  }, [fetchReviews]);

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <Topbar title="Reviews" />
      <main className="flex-1 overflow-y-auto p-6">
        <ReviewTable reviews={reviews} loading={loading} />
      </main>
    </div>
  );
}
