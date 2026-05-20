const steps = [
  {
    step: "01",
    title: "Connect your repo",
    body: "Drop in a GitHub repo. Noto indexes it so the RAG layer can pull domain-specific patterns into every review.",
  },
  {
    step: "02",
    title: "Open a pull request",
    body: "Noto picks up the diff and routes it through the multi-agent pipeline. Specialists analyze security, bugs, and performance in parallel.",
  },
  {
    step: "03",
    title: "Get a review you trust",
    body: "Severity-ranked findings with file + line precision, plus a synthesizer pass that filters noise. Every run reports cost and latency.",
  },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-t border-slate-900/80 bg-slate-950/60 py-24">
      <div className="mx-auto max-w-6xl px-6">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-indigo-400">How it works</p>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-100 sm:text-4xl">
            From PR opened to reviewed in under a minute.
          </h2>
        </div>

        <ol className="mt-16 grid gap-6 md:grid-cols-3">
          {steps.map((s, i) => (
            <li
              key={s.step}
              className="relative rounded-2xl border border-slate-800/80 bg-slate-900/40 p-6"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] tracking-[0.12em] text-slate-600">
                  STEP {s.step}
                </span>
                {i < steps.length - 1 && (
                  <span className="hidden text-slate-700 md:inline" aria-hidden>
                    →
                  </span>
                )}
              </div>
              <h3 className="mt-4 text-lg font-semibold text-slate-100">{s.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{s.body}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
