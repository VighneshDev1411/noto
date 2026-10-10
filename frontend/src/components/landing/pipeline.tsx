import { SectionHeading } from "@/components/landing/section-heading";
import { cn } from "@/lib/utils";

function Arrow() {
  return (
    <svg aria-hidden width={28} height={16} viewBox="0 0 28 16" fill="none" className="shrink-0 stroke-ink-faint" strokeWidth={1.6} strokeLinecap="round" strokeLinejoin="round">
      <path d="M2 8h22M18 3l6 5-6 5" />
    </svg>
  );
}

function Node({ caption, name, className }: { caption: string; name: string; className?: string }) {
  return (
    <div className={cn("flex flex-col gap-1 rounded-2xl px-5 py-4", className)}>
      <span className="font-mono text-[11px] uppercase tracking-[0.08em] opacity-75">{caption}</span>
      <span className="text-[15px] font-medium">{name}</span>
    </div>
  );
}

const specialists = ["Security", "Bugs", "Performance", "Style"];

export function Pipeline() {
  return (
    <section aria-labelledby="pipeline-title" className="mx-auto flex max-w-content flex-col gap-10 px-6 pb-[104px] max-md:px-4 max-md:pb-[72px]">
      <SectionHeading id="pipeline-title" eyebrow="01 — The pipeline" title="Every agent has one focused job." />

      <div className="rounded-4xl border border-line bg-surface p-9 max-md:p-6">
        <ol className="flex flex-wrap items-center gap-4">
          <li className="flex items-center gap-4">
            <Node caption="Webhook" name="PR opened" className="bg-bg text-ink" />
            <Arrow />
          </li>
          <li className="flex items-center gap-4">
            <Node caption="Plan" name="Planner + RAG" className="border border-line-strong bg-surface text-ink" />
            <Arrow />
          </li>
          <li className="flex items-center gap-4">
            <div className="grid grid-cols-2 gap-2 rounded-2xl bg-accent-soft p-2">
              {specialists.map((s) => (
                <span key={s} className="rounded-[10px] bg-surface px-3.5 py-2.5 text-sm font-medium text-accent">
                  {s}
                </span>
              ))}
            </div>
            <Arrow />
          </li>
          <li className="flex items-center gap-4">
            <Node caption="Merge" name="Synthesizer" className="border border-line-strong bg-surface text-ink" />
            <Arrow />
          </li>
          <li>
            <Node caption="Filter" name="Confidence judge" className="bg-accent text-white" />
          </li>
        </ol>
      </div>
    </section>
  );
}
