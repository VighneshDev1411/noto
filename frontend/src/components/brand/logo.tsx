import Link from "next/link";
import { cn } from "@/lib/utils";

interface LogoProps {
  href?: string | null;
  size?: "sm" | "md" | "lg";
  showWordmark?: boolean;
  className?: string;
}

const markSizes = {
  sm: "h-6 w-6",
  md: "h-7 w-7",
  lg: "h-9 w-9",
};

const iconSizes = {
  sm: "h-3 w-3",
  md: "h-3.5 w-3.5",
  lg: "h-4.5 w-4.5",
};

const textSizes = {
  sm: "text-sm",
  md: "text-[15px]",
  lg: "text-lg",
};

export function LogoMark({ size = "md", className }: { size?: "sm" | "md" | "lg"; className?: string }) {
  return (
    <span
      className={cn(
        "flex flex-shrink-0 items-center justify-center rounded-lg bg-indigo-600",
        markSizes[size],
        className,
      )}
    >
      <svg className={cn("text-white", iconSizes[size])} fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
      </svg>
    </span>
  );
}

export function Logo({ href = "/", size = "md", showWordmark = true, className }: LogoProps) {
  const content = (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <LogoMark size={size} />
      {showWordmark && (
        <span className={cn("font-semibold tracking-tight text-slate-100", textSizes[size])}>Noto</span>
      )}
    </span>
  );

  if (href === null) return content;
  return (
    <Link href={href} className="inline-flex items-center transition-opacity hover:opacity-90">
      {content}
    </Link>
  );
}
