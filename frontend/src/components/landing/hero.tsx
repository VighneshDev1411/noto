"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, buttonClasses } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Icon } from "@/components/ui/icon";
import { useAuth } from "@/lib/auth";
import { errorMessage } from "@/lib/errors";
import { useToast } from "@/components/ui/toast";

function ReviewPreview() {
  return (
    <div
      role="img"
      aria-label="Example review: a critical SQL injection finding with 94 confidence on pull request 142"
      className="flex w-full flex-col gap-4 rounded-3xl border border-line bg-surface p-6"
    >
      <div aria-hidden className="flex flex-wrap items-center gap-2.5">
        <span className="font-mono text-[13px] font-medium text-ink">PR #142</span>
        <span className="font-mono text-[13px] text-ink-muted">acme/payments-api</span>
        <Badge variant="status_completed" className="ml-auto">Completed</Badge>
      </div>

      <div aria-hidden className="overflow-hidden rounded-xl border border-track font-mono text-[12.5px] leading-[1.8]">
        <div className="border-b border-track bg-surface-muted px-4 py-2 text-ink-muted">src/api/users.py</div>
        <div className="flex gap-3 px-4 text-ink-2">
          <span className="w-6 text-right text-ink-faint">11</span>
          <span>return await db.execute(</span>
        </div>
        <div className="flex gap-3 overflow-hidden whitespace-nowrap bg-critical-bg px-4 text-critical-ink">
          <span className="w-6 text-right opacity-60">12</span>
          <span>- f&quot;SELECT * FROM users WHERE name LIKE &apos;%{"{q}"}%&apos;&quot;</span>
        </div>
        <div className="flex gap-3 overflow-hidden whitespace-nowrap bg-success-bg px-4 text-success-ink">
          <span className="w-6 text-right opacity-60">12</span>
          <span>+ text(&quot;SELECT * FROM users WHERE name LIKE :q&quot;), {"{"}&quot;q&quot;: f&quot;%{"{q}"}%&quot;{"}"}</span>
        </div>
      </div>

      <div aria-hidden className="flex flex-col gap-3 rounded-xl bg-surface-muted p-4">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="severity_critical">Critical</Badge>
          <Badge>Security</Badge>
          <span className="ml-auto font-mono text-xs text-ink-muted">confidence 94</span>
        </div>
        <p className="text-sm text-ink">User input is interpolated into raw SQL. Use a parameterized query.</p>
        <div className="flex flex-wrap gap-2">
          <span className="inline-flex h-8 items-center gap-1.5 rounded-[10px] bg-accent px-3 text-[13px] font-medium text-white">
            <Icon name="bolt" size={14} />
            Auto-fix
          </span>
          <span className="inline-flex h-8 items-center rounded-[10px] border border-line-strong bg-surface px-3 text-[13px] font-medium text-ink">
            Mark false positive
          </span>
        </div>
      </div>
    </div>
  );
}

export function Hero() {
  const { token, loginAsGuest } = useAuth();
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const toast = useToast();

  async function handleGuest() {
    setLoading(true);
    try {
      await loginAsGuest();
      router.push("/dashboard");
    } catch (err) {
      setLoading(false);
      toast.error(errorMessage(err, "guest"));
    }
  }

  return (
    <section className="mx-auto max-w-content px-6 pt-24 pb-[88px] max-md:px-4 max-md:pt-16 max-md:pb-[72px]">
      <div className="flex flex-wrap items-center gap-14">
        <div className="flex min-w-0 flex-[1_1_480px] flex-col items-start gap-7">
          <span className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3.5 py-1.5 text-[13px] text-ink-2">
            <span className="h-[7px] w-[7px] rounded-full bg-success-dot" />
            Multi-agent · Eval-driven · Cost-aware
          </span>

          <h1 className="text-[clamp(42px,6vw,72px)] font-medium leading-[1.03] tracking-[-0.035em] text-ink">
            Code review that <span className="font-serif font-normal italic text-accent">thinks</span> before it comments.
          </h1>

          <p className="max-w-[520px] text-lg font-light text-ink-2">
            Noto reviews every pull request with a multi-agent pipeline covering security, bugs, performance and
            style, then scores each finding so only the ones worth your time reach the PR.
          </p>

          <div className="flex flex-wrap gap-3">
            {token ? (
              <Link href="/dashboard" className={buttonClasses("primary", "lg")}>
                Open dashboard
                  <Icon name="arrowRight" size={16} />
              </Link>
            ) : (
              <>
                <Link href="/signup" className={buttonClasses("primary", "lg")}>
                Get started free
              </Link>
                <Button size="lg" variant="secondary" onClick={handleGuest} disabled={loading}>
                  {loading ? "Starting demo…" : "Try as guest"}
                </Button>
              </>
            )}
          </div>

          <p className="text-[13px] text-ink-muted">No credit card. Guest mode includes seeded demo data.</p>
        </div>

        <div className="flex min-w-0 flex-[1_1_420px]">
          <ReviewPreview />
        </div>
      </div>
    </section>
  );
}
