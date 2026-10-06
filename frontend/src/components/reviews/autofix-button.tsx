"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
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
      <a
        href={fixUrl}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center gap-2 rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500 transition-colors"
      >
        <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" d="M13.5 6H5.25A2.25 2.25 0 003 8.25v10.5A2.25 2.25 0 005.25 21h10.5A2.25 2.25 0 0018 18.75V10.5m-10.5 6L21 3m0 0h-5.25M21 3v5.25" />
        </svg>
        Fix PR ({applied}/{total} applied)
      </a>
    );
  }

  if (state === "pending" || state === "creating" || state === "loading") {
    return (
      <Button size="sm" variant="ghost" disabled className="text-xs">
        <svg className="mr-1.5 h-3 w-3 animate-spin" viewBox="0 0 24 24" fill="none">
          <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" className="opacity-25" />
          <path fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" className="opacity-75" />
        </svg>
        {state === "creating" ? "Creating Fix PR..." : "Queued..."}
      </Button>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <Button
        size="sm"
        variant={state === "failed" ? "ghost" : "primary"}
        onClick={() => void handleCreate()}
        className="text-xs"
      >
        {state === "failed" ? "Retry Auto-Fix" : "Generate Fix PR"}
      </Button>
    </div>
  );
}
