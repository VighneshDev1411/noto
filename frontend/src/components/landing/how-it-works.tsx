import { SectionHeading } from "@/components/landing/section-heading";

const steps = [
  {
    title: "Connect your repo",
    body: "Drop in a GitHub repo. Noto indexes it so the RAG layer can pull domain-specific patterns into every review.",
  },
  {
    title: "Open a pull request",
    body: "Noto picks up the diff and routes it through the multi-agent pipeline. Specialists analyze security, bugs, and performance in parallel.",
  },
  {
    title: "Get a review you trust",
    body: "Severity-ranked findings with file + line precision, plus a synthesizer pass that filters noise. Every run reports cost and latency.",
  },
];

export function HowItWorks() {
  return (
    <section
      id="how-it-works"
      aria-labelledby="how-title"
      className="mx-auto flex max-w-content scroll-mt-24 flex-col gap-10 px-6 pb-[104px] max-md:px-4 max-md:pb-[72px]"
    >
      <SectionHeading id="how-title" eyebrow="03 — How it works" title="From PR opened to reviewed in under a minute." />

      <ol className="grid grid-cols-[repeat(auto-fit,minmax(280px,1fr))] gap-5 max-sm:grid-cols-1">
        {steps.map((s, i) => (
          <li
            key={s.title}
            className="flex flex-col gap-3 rounded-3xl border border-line bg-surface p-[30px] transition-[border-color,transform] duration-200 motion-safe:hover:[transform:translateY(-2px)] hover:border-line-strong"
          >
            <span aria-hidden className="font-serif text-[40px] italic leading-none text-accent">
              {i + 1}
            </span>
            <h3 className="mt-2 text-xl font-medium tracking-[-0.015em] text-ink">{s.title}</h3>
            <p className="text-[15px] text-ink-2">{s.body}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
