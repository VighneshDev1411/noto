import Link from "next/link";
import { Icon } from "@/components/ui/icon";

interface DashboardNavbarProps {
  title: string;
  eyebrow?: string;
  back?: { href: string; label: string };
  children?: React.ReactNode;
}

export function DashboardNavbar({ title, eyebrow, back, children }: DashboardNavbarProps) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-8 py-5 max-md:px-4">
      <div className="flex min-w-0 flex-col gap-1">
        {back ? (
          <Link
            href={back.href}
            className="inline-flex w-fit items-center gap-1.5 rounded font-mono text-xs text-ink-muted transition-colors hover:text-accent"
          >
            <Icon name="arrowLeft" size={14} />
            {back.label}
          </Link>
        ) : (
          eyebrow && <span className="font-mono text-xs text-ink-muted">{eyebrow}</span>
        )}
        <h1 className="truncate text-2xl font-medium tracking-[-0.02em] text-ink">{title}</h1>
      </div>
      {children && <div className="flex flex-wrap items-center gap-2.5">{children}</div>}
    </header>
  );
}
