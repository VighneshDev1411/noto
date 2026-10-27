import { cn } from "@/lib/utils";

interface StatChipProps {
  label: string;
  value: React.ReactNode;
  className?: string;
}

export function StatChip({ label, value, className }: StatChipProps) {
  return (
    <div className={cn("flex flex-col gap-1 rounded-xl bg-bg px-4 py-3.5", className)}>
      <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-ink-muted">{label}</span>
      <span className="font-mono text-[17px] font-medium text-ink">{value}</span>
    </div>
  );
}
