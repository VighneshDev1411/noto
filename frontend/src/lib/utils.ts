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

export function formatRelative(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const minutes = Math.round(diff / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  if (days < 30) return `${days}d ago`;
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

export function reviewTitle(summary: string | null, prNumber: number): string {
  const line = summary?.split("\n").find((l) => l.trim().length > 0)?.replace(/^#+\s*/, "").trim() ?? "";
  const sentence = line.match(/^(.+?[.!?])(\s|$)/)?.[1] ?? line;
  const title = sentence.replace(/[.!?]$/, "");
  return title.length > 0 ? title : `Pull request #${prNumber}`;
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
