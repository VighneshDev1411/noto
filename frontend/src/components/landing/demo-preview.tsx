export function DemoPreview() {
  return (
    <section className="border-t border-slate-900/80 py-24">
      <div className="mx-auto max-w-6xl px-6">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-indigo-400">A peek inside</p>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-100 sm:text-4xl">
            Findings you can act on, not noise to ignore.
          </h2>
        </div>

        <div className="relative mx-auto mt-14 max-w-4xl">
          <div
            aria-hidden
            className="absolute -inset-x-12 -inset-y-8 -z-10 rounded-[2rem] bg-gradient-to-br from-indigo-500/10 via-transparent to-violet-500/10 blur-2xl"
          />
          <div className="overflow-hidden rounded-2xl border border-slate-800/80 bg-slate-950 shadow-2xl shadow-black/40">
            <div className="flex items-center justify-between border-b border-slate-800/70 px-5 py-3">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-red-500/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-500/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-500/70" />
              </div>
              <span className="font-mono text-[11px] text-slate-500">
                noto / review / #214 · feat: add user search
              </span>
              <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] font-medium text-emerald-400 ring-1 ring-inset ring-emerald-500/20">
                completed
              </span>
            </div>

            <div className="grid gap-0 md:grid-cols-[1fr_320px]">
              <div className="border-r border-slate-800/70 p-5">
                <div className="font-mono text-[11px] text-slate-500">
                  src/api/users.py
                </div>
                <pre className="mt-3 overflow-x-auto rounded-lg bg-slate-900/60 p-4 text-[12px] leading-relaxed">
<code><span className="text-slate-600">  10</span>  <span className="text-slate-300">async def</span> <span className="text-indigo-300">search_users</span>(q: <span className="text-slate-300">str</span>):
<span className="text-slate-600">  11</span>      <span className="text-slate-300">return await</span> db.execute(
<span className="rounded bg-red-500/10 px-1 text-red-300">  12      f<span className="text-amber-300">{"f\"SELECT * FROM users WHERE name LIKE '%{q}%'\""}</span>     ⚠</span>
<span className="text-slate-600">  13</span>      )
</code>
                </pre>

                <div className="mt-5 rounded-xl border border-red-500/20 bg-red-500/[0.06] p-4">
                  <div className="flex items-center gap-2">
                    <span className="rounded-full bg-red-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-red-300">
                      Critical
                    </span>
                    <span className="text-[10px] text-slate-500">security · line 12</span>
                  </div>
                  <p className="mt-2 text-sm font-medium text-slate-100">
                    SQL injection via f-string interpolation
                  </p>
                  <p className="mt-1 text-[13px] leading-relaxed text-slate-400">
                    User input <code className="font-mono text-slate-300">q</code> is concatenated into raw SQL.
                    Use parameterized queries: <code className="font-mono text-slate-300">db.execute(text(&quot;... LIKE :q&quot;), {`{`}q: f&quot;%{`{q}`}%&quot;{`}`})</code>.
                  </p>
                </div>
              </div>

              <div className="p-5">
                <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-slate-500">
                  Run summary
                </p>
                <dl className="mt-4 space-y-3 text-sm">
                  {[
                    ["Findings", "3"],
                    ["Critical", "1"],
                    ["High", "1"],
                    ["Cost", "$0.018"],
                    ["Latency", "9.2s"],
                    ["Tokens", "12.4k → 1.1k"],
                  ].map(([k, v]) => (
                    <div key={k} className="flex items-center justify-between">
                      <dt className="text-slate-500">{k}</dt>
                      <dd className="font-mono text-slate-200">{v}</dd>
                    </div>
                  ))}
                </dl>

                <div className="mt-6 rounded-lg border border-slate-800/80 bg-slate-900/40 p-3">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-slate-500">
                    Agents
                  </p>
                  <ul className="mt-2 space-y-1.5 font-mono text-[11px] text-slate-400">
                    <li>· planner <span className="text-slate-600">haiku</span></li>
                    <li>· security <span className="text-slate-600">sonnet</span></li>
                    <li>· performance <span className="text-slate-600">sonnet</span></li>
                    <li>· synthesizer <span className="text-slate-600">sonnet</span></li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
