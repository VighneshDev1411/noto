import { type ClassValue, clsx } from "clsx";

export function cn(...inputs: ClassValue[]) {
  return clsx(inputs);
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatCost(usd: number | null): string {
  if (usd === null) return "—";
  return `$${usd.toFixed(4)}`;
}

export function formatDuration(ms: number | null): string {
  if (ms === null) return "—";
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

export function formatTokens(n: number | null): string {
  if (n === null) return "—";
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`;
  return String(n);
}

export function severityColor(severity: string): string {
  switch (severity.toLowerCase()) {
    case "critical":
      return "bg-critical-bg text-critical-fg";
    case "high":
      return "bg-high-bg text-high-fg";
    case "medium":
      return "bg-medium-bg text-medium-fg";
    case "low":
      return "bg-low-bg text-low-fg";
    default:
      return "bg-bg text-ink-2";
  }
}

export function statusColor(status: string): string {
  switch (status.toLowerCase()) {
    case "completed":
      return "bg-success-bg text-success-fg";
    case "failed":
      return "bg-critical-bg text-critical-fg";
    default:
      return "bg-accent-soft text-accent";
  }
}
