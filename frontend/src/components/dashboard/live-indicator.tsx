"use client";

interface LiveIndicatorProps {
  active: boolean;
  repo?: string;
  prNumber?: number;
}

export function LiveIndicator({ active, repo, prNumber }: LiveIndicatorProps) {
  if (!active) return null;

  return (
    <div className="flex items-center gap-2 rounded-lg bg-indigo-500/10 px-3 py-1.5 text-xs text-indigo-400">
      <span className="relative flex h-2 w-2">
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-indigo-400 opacity-75" />
        <span className="relative inline-flex h-2 w-2 rounded-full bg-indigo-500" />
      </span>
      Reviewing{repo ? ` ${repo}` : ""}{prNumber ? ` #${prNumber}` : ""}
    </div>
  );
}
