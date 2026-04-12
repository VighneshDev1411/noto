"use client";

import { useCallback, useEffect, useState } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { DiffFile } from "@/components/reviews/diff-file";
import { api } from "@/lib/api";
import type { ReviewDiffResponse } from "@/types/api";

interface DiffViewProps {
  reviewId: string;
}

export function DiffView({ reviewId }: DiffViewProps) {
  const [diff, setDiff] = useState<ReviewDiffResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDiff = useCallback(async () => {
    try {
      const data = await api.get<ReviewDiffResponse>(`/reviews/${reviewId}/diff`);
      setDiff(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load diff");
    } finally {
      setLoading(false);
    }
  }, [reviewId]);

  useEffect(() => {
    void fetchDiff();
  }, [fetchDiff]);

  if (loading) {
    return (
      <div className="space-y-3">
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-32 w-full rounded-xl" />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-800/50 bg-red-900/20 p-4 text-sm text-red-400">
        {error}
      </div>
    );
  }

  if (!diff || diff.files.length === 0) {
    return (
      <div className="rounded-xl border border-slate-800 p-8 text-center text-sm text-slate-500">
        No diff data available
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {diff.files.map((file) => (
        <DiffFile key={file.path} file={file} reviewId={reviewId} />
      ))}
    </div>
  );
}
