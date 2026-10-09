import { cn } from "@/lib/utils";

interface FilterPillProps {
  selected: boolean;
  onClick: () => void;
  children: React.ReactNode;
}

export function FilterPill({ selected, onClick, children }: FilterPillProps) {
  return (
    <button
      type="button"
      aria-pressed={selected}
      onClick={onClick}
      className={cn(
        "rounded-full border px-3.5 py-2 text-[13px] font-medium transition-colors duration-200",
        selected
          ? "border-accent bg-accent-soft text-accent"
          : "border-line-strong bg-surface text-ink-2 hover:text-ink"
      )}
    >
      {children}
    </button>
  );
}
