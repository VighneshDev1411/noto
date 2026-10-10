import { IconTile } from "@/components/ui/icon-tile";
import { SectionHeading } from "@/components/landing/section-heading";

const features = [
  {
    title: "Multi-agent pipeline",
    body: "Planner, RAG, specialist agents, synthesizer, then a judge. Each agent has a focused job. LangGraph orchestrates the whole flow.",
    icon: (
      <path d="M9 4.5v4.6m6-4.6v4.6M9 14.9v4.6m6-4.6v4.6M4.5 9h4.6m-4.6 6h4.6M14.9 9h4.6m-4.6 6h4.6M9 9h6v6H9z" />
    ),
  },
  {
    title: "RAG that learns",
    body: "Findings get embedded and recalled. The agent surfaces patterns specific to your codebase, not generic lint rules.",
    icon: (
      <path d="M12 6.042A8.967 8.967 0 006 3.75c-1.052 0-2.062.18-3 .512v14.25A8.987 8.987 0 016 18c2.305 0 4.408.867 6 2.292m0-14.25a8.966 8.966 0 016-2.292c1.052 0 2.062.18 3 .512v14.25A8.987 8.987 0 0018 18a8.967 8.967 0 00-6 2.292m0-14.25v14.25" />
    ),
  },
  {
    title: "MCP integration",
    body: "An MCP server exposes the agent to Claude Desktop and any MCP client. Bring reviews into the tools you already use.",
    icon: (
      <path d="M13.5 21v-7.5a.75.75 0 01.75-.75h3a.75.75 0 01.75.75V21m-4.5 0H2.36m11.14 0H18m0 0h3.64m-1.39 0V9.349m-16.5 11.65V9.35m0 0a3.001 3.001 0 003.75-.615A2.993 2.993 0 009.75 9.75c.896 0 1.7-.393 2.25-1.016a2.993 2.993 0 002.25 1.016c.896 0 1.7-.393 2.25-1.015a3.001 3.001 0 003.75.614m-16.5 0a3.004 3.004 0 01-.621-4.72L4.318 3.44A1.5 1.5 0 015.378 3h13.243a1.5 1.5 0 011.06.44l1.19 1.189a3 3 0 01-.621 4.72m-13.5 8.65h3.75a.75.75 0 00.75-.75V13.5a.75.75 0 00-.75-.75H6.75a.75.75 0 00-.75.75v3.75c0 .415.336.75.75.75z" />
    ),
  },
  {
    title: "Evaluation harness",
    body: "50+ labeled fixtures measure precision, recall, F1, false-positive rate, and $/PR. Every change is benchmarked.",
    icon: (
      <path d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 013 19.875v-6.75zM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V8.625zM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V4.125z" />
    ),
  },
  {
    title: "Cost-aware routing",
    body: "Cheap models triage; powerful models reason. Prompt caching cuts tokens further. You see the dollar cost of every review.",
    icon: (
      <path d="M12 6v12m-3-2.818l.879.659c1.171.879 3.07.879 4.242 0 1.172-.879 1.172-2.303 0-3.182C13.536 12.219 12.768 12 12 12c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
    ),
  },
  {
    title: "Severity that means something",
    body: "Critical / High / Medium / Low. Tuned against ground-truth fixtures so 'critical' actually breaks production, not just lints.",
    icon: (
      <path d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
    ),
  },
];

export function Features() {
  return (
    <section
      id="features"
      aria-labelledby="features-title"
      className="mx-auto flex max-w-content scroll-mt-24 flex-col gap-10 px-6 pb-[104px] max-md:px-4 max-md:pb-[72px]"
    >
      <SectionHeading id="features-title" eyebrow="02 — Features" title="Built for engineers who care about the diff." />

      <ul className="grid grid-cols-[repeat(auto-fit,minmax(300px,1fr))] gap-5 max-sm:grid-cols-1">
        {features.map((f) => (
          <li
            key={f.title}
            className="flex flex-col gap-3 rounded-3xl border border-line bg-surface p-[30px] transition-[border-color,transform] duration-200 motion-safe:hover:[transform:translateY(-2px)] hover:border-line-strong"
          >
            <IconTile>
              <svg width={22} height={22} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round">
                {f.icon}
              </svg>
            </IconTile>
            <h3 className="mt-2 text-xl font-medium tracking-[-0.015em] text-ink">{f.title}</h3>
            <p className="text-[15px] text-ink-2">{f.body}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
