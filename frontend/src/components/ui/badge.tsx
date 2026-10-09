import { cn } from "@/lib/utils";
import { HTMLAttributes } from "react";

export type BadgeVariant =
  | "default"
  | "success"
  | "warning"
  | "error"
  | "info"
  | "severity_critical"
  | "severity_high"
  | "severity_medium"
  | "severity_low"
  | "status_completed"
  | "status_failed"
  | "status_running"
  | "status_pending";

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
}

const variants: Record<BadgeVariant, string> = {
  default: "border-line bg-surface text-ink-2",
  success: "border-transparent bg-success-bg text-success-fg",
  warning: "border-transparent bg-high-bg text-high-fg",
  error: "border-transparent bg-critical-bg text-critical-fg",
  info: "border-transparent bg-accent-soft text-accent",
  severity_critical: "border-transparent bg-critical-bg text-critical-fg",
  severity_high: "border-transparent bg-high-bg text-high-fg",
  severity_medium: "border-transparent bg-medium-bg text-medium-fg",
  severity_low: "border-transparent bg-low-bg text-low-fg",
  status_completed: "border-transparent bg-success-bg text-success-fg",
  status_failed: "border-transparent bg-critical-bg text-critical-fg",
  status_running: "border-transparent bg-accent-soft text-accent",
  status_pending: "border-transparent bg-accent-soft text-accent",
};

export function severityVariant(severity: string): BadgeVariant {
  switch (severity.toLowerCase()) {
    case "critical":
      return "severity_critical";
    case "high":
      return "severity_high";
    case "medium":
      return "severity_medium";
    case "low":
      return "severity_low";
    default:
      return "default";
  }
}

export function Badge({ className, variant = "default", children, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-1 text-xs font-medium leading-none",
        variants[variant],
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
}
