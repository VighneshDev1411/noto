"use client";

interface LiveIndicatorProps {
  active: boolean;
  repo?: string;
  prNumber?: number;
}

export function LiveIndicator({ active, repo, prNumber }: LiveIndicatorProps) {
  return (
    <span
      role="status"
      className="inline-flex items-center gap-2 rounded-full bg-success-bg px-3 py-1.5 text-[13px] font-medium text-success-fg"
    >
      <span className="h-[7px] w-[7px] rounded-full bg-success-dot animate-pulse-dot" />
      {active ? `Reviewing${repo ? ` ${repo}` : ""}${prNumber ? ` #${prNumber}` : ""}` : "Live"}
    </span>
  );
}
