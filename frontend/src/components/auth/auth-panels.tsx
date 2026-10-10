import { Badge } from "@/components/ui/badge";
import { ConfidenceMeter } from "@/components/ui/confidence-meter";
import { Icon } from "@/components/ui/icon";
import { Eyebrow } from "@/components/ui/mono-label";

const heading = "text-[42px] font-medium leading-[1.1] tracking-[-0.03em] text-ink max-md:text-[32px]";
const accent = "font-serif font-normal italic text-accent";

const bullets = [
  "Parallel specialist agents for security, bugs, performance and style",
  "Learns from your feedback replies on every finding",
  "Cost and latency reported on every review",
];

export function SignInPanel() {
  return (
    <>
      <div className="flex flex-col gap-3.5">
        <Eyebrow>Reviews you can trust</Eyebrow>
        <h2 className={heading}>
          Every finding is <span className={accent}>scored</span> before it reaches your PR.
        </h2>
      </div>
      <div className="flex max-w-[520px] flex-col gap-3 rounded-2xl border border-line bg-surface p-5">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="severity_high">High</Badge>
          <Badge>Bug</Badge>
          <span className="font-mono text-[13px] text-ink-2">stripe.py:58</span>
          <ConfidenceMeter score={88} className="ml-auto" />
        </div>
        <p className="text-[15px] text-ink">Retry loop re-sends the charge without an idempotency key.</p>
      </div>
      <ul className="flex flex-col gap-3">
        {bullets.map((b) => (
          <li key={b} className="flex items-start gap-2.5 text-[15px] text-ink-2">
            <Icon name="check" size={18} className="mt-0.5 text-accent" />
            {b}
          </li>
        ))}
      </ul>
    </>
  );
}

const steps = [
  { title: "Create your account", sub: "Email and password, or start as a guest." },
  { title: "Connect a repository", sub: "Add owner/repo and Noto registers the webhook." },
  { title: "Open a pull request", sub: "Findings land on the PR in under a minute." },
];

export function SignUpPanel() {
  return (
    <>
      <div className="flex flex-col gap-3.5">
        <Eyebrow>Up and running in three steps</Eyebrow>
        <h2 className={heading}>
          Your first review, <span className={accent}>minutes</span> from now.
        </h2>
      </div>
      <ol className="flex max-w-[520px] flex-col gap-3">
        {steps.map((s, i) => (
          <li key={s.title} className="flex items-center gap-4 rounded-2xl border border-line bg-surface px-5 py-[18px]">
            <span className="w-6 font-serif text-[32px] italic leading-none text-accent">{i + 1}</span>
            <div className="flex flex-col">
              <span className="font-medium text-ink">{s.title}</span>
              <span className="text-sm text-ink-2">{s.sub}</span>
            </div>
          </li>
        ))}
      </ol>
    </>
  );
}
