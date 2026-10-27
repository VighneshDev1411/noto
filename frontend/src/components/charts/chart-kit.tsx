"use client";

import type { TooltipProps } from "recharts";
import { cn } from "@/lib/utils";

export const axisTick = {
  fill: "var(--ink-muted)",
  fontSize: 11,
  fontFamily: "var(--font-geist-mono), ui-monospace, monospace",
};

export const axisProps = {
  axisLine: false,
  tickLine: false,
  tick: axisTick,
} as const;

export const gridProps = {
  vertical: false,
  stroke: "var(--grid)",
} as const;

export const lineProps = {
  stroke: "var(--accent)",
  strokeWidth: 2,
  dot: { r: 4, fill: "var(--accent)", stroke: "var(--surface)", strokeWidth: 2 },
  activeDot: { r: 5, fill: "var(--accent)", stroke: "var(--surface)", strokeWidth: 2 },
} as const;

export function ChartTooltip({
  active,
  payload,
  label,
  formatLabel,
  formatValue,
}: TooltipProps<number, string> & {
  formatLabel?: (label: string) => string;
  formatValue?: (value: number) => string;
}) {
  if (!active || !payload?.length) return null;
  const value = payload[0].value as number;
  return (
    <div className="rounded-xl border border-line bg-surface px-3 py-2 text-[13px]">
      <p className="font-mono text-xs text-ink-2">{formatLabel ? formatLabel(String(label)) : label}</p>
      <p className="font-medium text-ink">
        {payload[0].name}: {formatValue ? formatValue(value) : value}
      </p>
    </div>
  );
}

interface ChartCardProps {
  title: string;
  note?: React.ReactNode;
  summary: string;
  className?: string;
  children: React.ReactNode;
}

export function ChartCard({ title, note, summary, className, children }: ChartCardProps) {
  return (
    <section className={cn("flex min-w-0 flex-col gap-4 rounded-3xl border border-line bg-surface p-6", className)}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-[17px] font-medium text-ink">{title}</h2>
        {note && <span className="font-mono text-xs text-ink-muted">{note}</span>}
      </div>
      <div role="img" aria-label={summary}>
        {children}
      </div>
    </section>
  );
}

export function ChartEmpty({ children, height = 200 }: { children: React.ReactNode; height?: number }) {
  return (
    <div style={{ height }} className="flex items-center justify-center rounded-2xl bg-bg text-sm text-ink-muted">
      {children}
    </div>
  );
}

export function SrTable({ caption, rows }: { caption: string; rows: [string, string][] }) {
  return (
    <table className="sr-only">
      <caption>{caption}</caption>
      <tbody>
        {rows.map(([k, v]) => (
          <tr key={k}>
            <th scope="row">{k}</th>
            <td>{v}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
