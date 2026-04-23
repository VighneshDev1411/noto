import { cn } from "@/lib/utils";
import { HTMLAttributes } from "react";

type BadgeVariant =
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
  default: "bg-slate-800/80 text-slate-400 border-slate-700",
  success: "bg-emerald-900/30 text-emerald-400 border-emerald-800/40",
  warning: "bg-amber-900/30 text-amber-400 border-amber-800/40",
  error: "bg-red-900/30 text-red-400 border-red-800/40",
  info: "bg-blue-900/30 text-blue-400 border-blue-800/40",
  severity_critical: "bg-red-900/30 text-red-400 border-red-800/40",
  severity_high: "bg-orange-900/30 text-orange-400 border-orange-800/40",
  severity_medium: "bg-amber-900/30 text-amber-400 border-amber-800/40",
  severity_low: "bg-blue-900/30 text-blue-400 border-blue-800/40",
  status_completed: "bg-emerald-900/30 text-emerald-400 border-emerald-800/40",
  status_failed: "bg-red-900/30 text-red-400 border-red-800/40",
  status_running: "bg-indigo-900/30 text-indigo-400 border-indigo-800/40",
  status_pending: "bg-slate-800 text-slate-400 border-slate-700",
};

export function Badge({ className, variant = "default", children, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium",
        variants[variant],
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
}
