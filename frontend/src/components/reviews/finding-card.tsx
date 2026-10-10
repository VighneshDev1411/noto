"use client";

import { useState } from "react";
import { Badge, severityVariant } from "@/components/ui/badge";
import { ConfidenceMeter } from "@/components/ui/confidence-meter";
import { Icon } from "@/components/ui/icon";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { useToast } from "@/components/ui/toast";
import type { ReviewCommentResponse, ApplyFixResponse } from "@/types/api";

type FeedbackSignal = "accepted" | "false_positive" | "fixed" | "dismissed";

interface FindingCardProps {
  finding: ReviewCommentResponse;
  reviewId?: string;
}

export function FindingCard({ finding, reviewId }: FindingCardProps) {
  const hasSuggestion = finding.body.includes("```suggestion");
  const [bodyText, suggestion] = hasSuggestion
    ? finding.body.split("```suggestion")
    : [finding.body, null];

  const [applyState, setApplyState] = useState<"idle" | "loading" | "applied" | "error">("idle");
  const toast = useToast();
  const [feedbackSignal, setFeedbackSignal] = useState<FeedbackSignal | null>(null);
  const [feedbackLoading, setFeedbackLoading] = useState(false);

  async function handleApplyFix() {
    if (!reviewId) return;
    setApplyState("loading");
    try {
      await api.post<ApplyFixResponse>(`/reviews/${reviewId}/comments/${finding.id}/apply-fix`, {});
      setApplyState("applied");
    } catch (err) {
      setApplyState("error");
      toast.error(errorMessage(err, "applyFix"));
    }
  }

  async function handleFeedback(signal: FeedbackSignal) {
    if (!reviewId || feedbackSignal || feedbackLoading) return;
    setFeedbackLoading(true);
    try {
      await api.post(`/reviews/${reviewId}/comments/${finding.id}/feedback`, { signal });
      setFeedbackSignal(signal);
    } catch (err) {
      toast.error(errorMessage(err, "feedback"));
    } finally {
      setFeedbackLoading(false);
    }
  }

  return (
    <article className="flex flex-col gap-3 rounded-2xl border border-line bg-surface p-[22px] transition-colors duration-200 hover:border-line-strong">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={severityVariant(finding.severity)} className="capitalize">{finding.severity}</Badge>
        <Badge className="capitalize">{finding.category}</Badge>
        <span className="min-w-0 break-all font-mono text-[13px] text-ink-2">
          {finding.file_path}:{finding.line_number}
        </span>
        {finding.confidence_score != null && <ConfidenceMeter score={finding.confidence_score} className="ml-auto" />}
      </div>

      <p className="whitespace-pre-wrap text-[15px] text-ink">{bodyText.trim()}</p>

      {suggestion && (
        <div className="overflow-hidden rounded-xl border border-track">
          <div className="flex items-center justify-between gap-2 border-b border-track bg-surface-muted px-4 py-2.5">
            <span className="flex items-center gap-2 text-[13px] font-medium text-ink">
              <Icon name="check" size={16} className="text-success-fg" />
              Suggested fix
            </span>
            {reviewId && (
              <Button
                size="sm"
                variant={applyState === "applied" ? "ghost" : "primary"}
                onClick={() => void handleApplyFix()}
                disabled={applyState === "loading" || applyState === "applied"}
              >
                {applyState === "idle" && "Apply fix"}
                {applyState === "loading" && "Applying…"}
                {applyState === "applied" && (
                  <>
                    <Icon name="check" size={14} />
                    Applied
                  </>
                )}
                {applyState === "error" && "Retry"}
              </Button>
            )}
          </div>
          <pre className="overflow-x-auto bg-success-bg px-4 py-3 font-mono text-[13px] leading-[1.8] text-success-ink">
            {suggestion.replace("```", "").trim()}
          </pre>
        </div>
      )}

      {reviewId && (
        <div className="flex flex-wrap items-center gap-2 border-t border-track pt-3">
          {feedbackSignal ? (
            <span role="status" className="inline-flex items-center gap-1.5 text-[13px] text-ink-2">
              <Icon name="check" size={14} className="text-success-fg" />
              {feedbackSignal === "accepted" && "Marked as helpful"}
              {feedbackSignal === "false_positive" && "Marked as false positive"}
              {feedbackSignal === "fixed" && "Marked as fixed"}
              {feedbackSignal === "dismissed" && "Dismissed"}
            </span>
          ) : (
            <>
              <span className="mr-1 text-[13px] text-ink-muted">Was this helpful?</span>
              {(
                [
                  { signal: "accepted" as FeedbackSignal, label: "Accept", icon: "thumbUp" as const },
                  { signal: "false_positive" as FeedbackSignal, label: "False positive", icon: "thumbDown" as const },
                  { signal: "fixed" as FeedbackSignal, label: "Fixed", icon: "check" as const },
                ] as const
              ).map(({ signal, label, icon }) => (
                <Button
                  key={signal}
                  size="sm"
                  variant="secondary"
                  disabled={feedbackLoading}
                  onClick={() => void handleFeedback(signal)}
                >
                  <Icon name={icon} size={14} />
                  {label}
                </Button>
              ))}
            </>
          )}
        </div>
      )}
    </article>
  );
}
