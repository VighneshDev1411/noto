import { cn } from "@/lib/utils";

export function IconTile({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn("flex h-11 w-11 shrink-0 items-center justify-center rounded-[12px] bg-accent-soft text-accent", className)}
    >
      {children}
    </span>
  );
}
