"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { ReplayResponse } from "@/types/api";
import { ReplayDiff } from "./replay-diff";

interface ReplayButtonProps {
  reviewId: string;
}

type ReplayState = "idle" | "loading" | "done" | "failed";

export function ReplayButton({ reviewId }: ReplayButtonProps) {
  const [state, setState] = useState<ReplayState>("idle");
  const [result, setResult] = useState<ReplayResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);

  async function handleReplay() {
    setState("loading");
    setError(null);
    try {
      const data = await api.post<ReplayResponse>(`/reviews/${reviewId}/replay`, {});
      setResult(data);
      setState("done");
      setModalOpen(true);
    } catch (e) {
      setState("failed");
      setError(e instanceof Error ? e.message : "Replay failed");
    }
  }

  if (state === "loading") {
    return (
      <Button size="sm" variant="ghost" disabled className="text-xs">
        <svg className="mr-1.5 h-3 w-3 animate-spin" viewBox="0 0 24 24" fill="none">
          <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" className="opacity-25" />
          <path fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" className="opacity-75" />
        </svg>
        Replaying…
      </Button>
    );
  }

  return (
    <>
      <div className="flex items-center gap-2">
        <Button
          size="sm"
          variant="secondary"
          onClick={() => void handleReplay()}
          className="text-xs"
        >
          {state === "done" ? "↩ Re-run Replay" : state === "failed" ? "Retry Replay" : "↩ Replay with Current Prompts"}
        </Button>
        {state === "done" && result && (
          <button
            onClick={() => setModalOpen(true)}
            className="text-[11px] text-indigo-400 hover:text-indigo-300 hover:underline"
          >
            View diff ({result.added} added · {result.dropped} dropped)
          </button>
        )}
        {error && <span className="text-[10px] text-red-400">{error}</span>}
      </div>

      {result && (
        <ReplayDiff
          open={modalOpen}
          onClose={() => setModalOpen(false)}
          result={result}
        />
      )}
    </>
  );
}
