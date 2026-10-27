"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button, buttonClasses } from "@/components/ui/button";
import { Icon, Spinner } from "@/components/ui/icon";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { useToast } from "@/components/ui/toast";
import type { AutoFixResponse } from "@/types/api";

interface AutoFixButtonProps {
  reviewId: string;
}

type AutoFixState = "idle" | "loading" | "pending" | "creating" | "created" | "failed";

export function AutoFixButton({ reviewId }: AutoFixButtonProps) {
  const [state, setState] = useState<AutoFixState>("idle");
  const [fixUrl, setFixUrl] = useState<string | null>(null);
  const [applied, setApplied] = useState(0);
  const [total, setTotal] = useState(0);
  const toast = useToast();
  const stateRef = useRef<AutoFixState>("idle");

  const updateState = useCallback((next: AutoFixState) => {
    stateRef.current = next;
    setState(next);
  }, []);

  const checkStatus = useCallback(async () => {
    try {
      const data = await api.get<AutoFixResponse>(`/reviews/${reviewId}/auto-fix`);
      const next = data.status as AutoFixState;
      const wasRunning = stateRef.current === "pending" || stateRef.current === "creating";
      if (wasRunning && next === "failed") toast.error(errorMessage(null, "autofix"));
      updateState(next);
      setFixUrl(data.fix_pr_url);
      setApplied(data.applied_count);
      setTotal(data.findings_count);
    } catch {
      return;
    }
  }, [reviewId, toast, updateState]);

  useEffect(() => {
    void checkStatus();
  }, [checkStatus]);

  useEffect(() => {
    if (state !== "pending" && state !== "creating") return;
    const interval = setInterval(() => void checkStatus(), 3000);
    return () => clearInterval(interval);
  }, [state, checkStatus]);

  async function handleCreate() {
    updateState("loading");
    try {
      const data = await api.post<AutoFixResponse>(`/reviews/${reviewId}/auto-fix`, {});
      updateState(data.status as AutoFixState);
    } catch (e) {
      updateState("failed");
      toast.error(errorMessage(e, "autofix"));
    }
  }

  if (state === "created" && fixUrl) {
    return (
      <a href={fixUrl} target="_blank" rel="noopener noreferrer" className={buttonClasses("primary", "md")}>
        <Icon name="arrowUpRight" size={16} />
        View fix PR
        <span className="font-mono text-xs opacity-80">
          {applied}/{total}
        </span>
      </a>
    );
  }

  const busy = state === "pending" || state === "creating" || state === "loading";

  return (
    <Button onClick={() => void handleCreate()} disabled={busy}>
      {busy ? <Spinner className="h-3.5 w-3.5" /> : <Icon name="bolt" size={16} />}
      {state === "creating" ? "Creating fix PR…" : busy ? "Queued…" : state === "failed" ? "Retry auto-fix" : "Open auto-fix PR"}
    </Button>
  );
}
