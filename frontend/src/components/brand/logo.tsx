import Link from "next/link";
import { cn } from "@/lib/utils";

interface LogoProps {
  href?: string | null;
  showWordmark?: boolean;
  className?: string;
}

export function LogoMark({ className }: { className?: string }) {
  return (
    <span
      aria-hidden
      className={cn("flex h-[30px] w-[30px] shrink-0 items-center justify-center rounded-[9px] bg-accent text-white", className)}
    >
      <svg width={16} height={16} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round">
        <path d="M6 18V6l12 12V6" />
      </svg>
    </span>
  );
}

export function Logo({ href = "/", showWordmark = true, className }: LogoProps) {
  const content = (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <LogoMark />
      {showWordmark && <span className="text-[17px] font-semibold tracking-[-0.01em] text-ink">noto</span>}
    </span>
  );

  if (href === null) return content;
  return (
    <Link href={href} aria-label="noto home" className="inline-flex items-center rounded-[10px]">
      {content}
    </Link>
  );
}
