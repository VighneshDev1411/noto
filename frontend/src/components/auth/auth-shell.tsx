import { Logo } from "@/components/brand/logo";

export function AuthShell({ children, panel }: { children: React.ReactNode; panel: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-wrap gap-4 bg-bg p-4">
      <div className="flex min-w-0 flex-[1_1_460px] flex-col px-6 py-4 max-sm:px-2">
        <Logo href="/" className="self-start" />
        <main className="flex flex-1 items-center justify-center py-12">
          <div className="flex w-full max-w-[400px] flex-col gap-6">{children}</div>
        </main>
      </div>
      <aside
        aria-hidden
        className="flex min-w-0 flex-[1_1_460px] flex-col justify-center gap-7 rounded-4xl bg-surface-tint p-[clamp(32px,5vw,64px)]"
      >
        {panel}
      </aside>
    </div>
  );
}
