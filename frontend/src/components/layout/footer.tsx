import { cn } from "@/lib/utils";

export function Footer({ className }: { className?: string }) {
  const year = new Date().getFullYear();
  return (
    <footer className={cn("border-t border-line", className)}>
      <div className="mx-auto flex max-w-content flex-wrap items-center justify-between gap-3 px-6 py-8 text-[13px] text-ink-muted max-md:px-4">
        <span>© {year} Noto</span>
        <span className="font-mono">FastAPI · LangGraph · Claude · pgvector</span>
      </div>
    </footer>
  );
}
