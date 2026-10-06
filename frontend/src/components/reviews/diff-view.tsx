"use client";

import { useCallback, useEffect, useState } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { DiffFile } from "@/components/reviews/diff-file";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { LoadError } from "@/components/ui/load-error";
import type { ReviewDiffResponse } from "@/types/api";

interface DiffViewProps {
  reviewId: string;
}

export function DiffView({ reviewId }: DiffViewProps) {
  const [diff, setDiff] = useState<ReviewDiffResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDiff = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.get<ReviewDiffResponse>(`/reviews/${reviewId}/diff`);
      setDiff(data);
    } catch (e) {
      setError(errorMessage(e, "diff"));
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
      <LoadError message={error} onRetry={() => void fetchDiff()} />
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
