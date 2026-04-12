"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { severityColor } from "@/lib/utils";
import { api } from "@/lib/api";
import type { ReviewCommentResponse, ApplyFixResponse } from "@/types/api";
import { cn } from "@/lib/utils";

interface FindingCardProps {
  finding: ReviewCommentResponse;
  reviewId?: string;
}

function SeverityBadge({ severity }: { severity: string }) {
  const colorClass = severityColor(severity);
  let variant: "error" | "warning" | "info" | "default" = "default";
  if (severity === "critical" || severity === "high") variant = "error";
  else if (severity === "medium") variant = "warning";
  else if (severity === "low") variant = "info";
  return (
    <Badge
      variant={variant}
      className={cn("capitalize", colorClass)}
    >
      {severity}
    </Badge>
  );
}

export function FindingCard({ finding, reviewId }: FindingCardProps) {
  const hasSuggestion = finding.body.includes("```suggestion");
  const [bodyText, suggestion] = hasSuggestion
    ? finding.body.split("```suggestion")
    : [finding.body, null];

  const [applyState, setApplyState] = useState<"idle" | "loading" | "applied" | "error">("idle");

  async function handleApplyFix() {
    if (!reviewId) return;
    setApplyState("loading");
    try {
      await api.post<ApplyFixResponse>(`/reviews/${reviewId}/comments/${finding.id}/apply-fix`, {});
      setApplyState("applied");
    } catch {
      setApplyState("error");
    }
  }

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-4 space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <SeverityBadge severity={finding.severity} />
          <Badge variant="default">{finding.category}</Badge>
          {finding.confidence_score != null && (
            <Badge
              variant="default"
              className={cn(
                "text-[10px]",
                finding.confidence_score >= 80
                  ? "bg-emerald-900/40 text-emerald-400"
                  : finding.confidence_score >= 50
                  ? "bg-amber-900/40 text-amber-400"
                  : "bg-slate-800 text-slate-400"
              )}
            >
              {finding.confidence_score}% confidence
            </Badge>
          )}
        </div>
        <span className="shrink-0 font-mono text-xs text-slate-500">
          {finding.file_path}:{finding.line_number}
        </span>
      </div>

      <p className="text-sm text-slate-300 whitespace-pre-wrap">{bodyText.trim()}</p>

      {suggestion && (
        <div className="rounded-md border border-emerald-800/40 bg-emerald-900/10 overflow-hidden">
          <div className="flex items-center justify-between gap-2 border-b border-emerald-800/30 px-3 py-1.5">
            <div className="flex items-center gap-2">
              <svg className="h-3 w-3 text-emerald-500" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
              </svg>
              <span className="text-xs font-medium text-emerald-400">Suggested fix</span>
            </div>
            {reviewId && (
              <Button
                size="sm"
                variant={applyState === "applied" ? "ghost" : "primary"}
                onClick={() => void handleApplyFix()}
                disabled={applyState === "loading" || applyState === "applied"}
                className="h-6 text-[10px]"
              >
                {applyState === "idle" && "Apply Fix"}
                {applyState === "loading" && "Applying..."}
                {applyState === "applied" && "Applied ✓"}
                {applyState === "error" && "Failed — Retry"}
              </Button>
            )}
          </div>
          <pre className="overflow-x-auto p-3 text-xs text-emerald-300 font-mono whitespace-pre">
            {suggestion.replace("```", "").trim()}
          </pre>
        </div>
      )}
    </div>
  );
}
