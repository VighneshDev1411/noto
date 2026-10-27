import { cn } from "@/lib/utils";
import { MonoLabel } from "@/components/ui/mono-label";

interface StatTileProps {
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
  className?: string;
}

export function StatTile({ label, value, sub, className }: StatTileProps) {
  return (
    <div className={cn("flex flex-col gap-1.5 rounded-2xl border border-line bg-surface p-[22px]", className)}>
      <MonoLabel>{label}</MonoLabel>
      <span className="text-[32px] font-medium leading-tight tracking-[-0.02em] text-ink">{value}</span>
      {sub && <span className="text-[13px] text-ink-3">{sub}</span>}
    </div>
  );
}
