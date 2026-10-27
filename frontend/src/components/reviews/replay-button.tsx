"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Icon, Spinner } from "@/components/ui/icon";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { useToast } from "@/components/ui/toast";
import type { ReplayResponse } from "@/types/api";
import { ReplayDiff } from "./replay-diff";

interface ReplayButtonProps {
  reviewId: string;
}

type ReplayState = "idle" | "loading" | "done" | "failed";

export function ReplayButton({ reviewId }: ReplayButtonProps) {
  const [state, setState] = useState<ReplayState>("idle");
  const [result, setResult] = useState<ReplayResponse | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const toast = useToast();

  async function handleReplay() {
    setState("loading");
    try {
      const data = await api.post<ReplayResponse>(`/reviews/${reviewId}/replay`, {});
      setResult(data);
      setState("done");
      setModalOpen(true);
    } catch (e) {
      setState("failed");
      toast.error(errorMessage(e, "replay"));
    }
  }

  return (
    <>
      <Button variant="secondary" onClick={() => void handleReplay()} disabled={state === "loading"}>
        {state === "loading" ? <Spinner className="h-3.5 w-3.5" /> : <Icon name="rotate" size={16} />}
        {state === "loading" ? "Replaying…" : state === "failed" ? "Retry replay" : state === "done" ? "Re-run replay" : "Replay"}
      </Button>
      {state === "done" && result && (
        <Button variant="ghost" onClick={() => setModalOpen(true)}>
          View diff
          <span className="font-mono text-xs">
            +{result.added} −{result.dropped}
          </span>
        </Button>
      )}

      {result && <ReplayDiff open={modalOpen} onClose={() => setModalOpen(false)} result={result} />}
    </>
  );
}
