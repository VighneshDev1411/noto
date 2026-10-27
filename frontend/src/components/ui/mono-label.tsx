import { cn } from "@/lib/utils";

export function MonoLabel({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <span className={cn("font-mono text-xs uppercase tracking-[0.08em] text-ink-muted", className)}>{children}</span>
  );
}

export function Eyebrow({ children, className }: { children: React.ReactNode; className?: string }) {
  return <p className={cn("font-mono text-[13px] text-accent", className)}>{children}</p>;
}
