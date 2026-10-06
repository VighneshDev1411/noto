"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth";
import { errorMessage } from "@/lib/errors";
import { useToast } from "@/components/ui/toast";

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
    <section className="relative overflow-hidden">
      <div
        aria-hidden
        className="absolute inset-x-0 -top-32 -z-10 flex justify-center"
      >
        <div className="h-[420px] w-[820px] rounded-full bg-indigo-600/10 blur-[120px]" />
      </div>

      <div className="mx-auto max-w-6xl px-6 pt-20 pb-24 text-center">
        <span className="inline-flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900/60 px-3 py-1 text-xs text-slate-400">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
          Multi-agent · Eval-driven · Cost-aware
        </span>

        <h1 className="mx-auto mt-6 max-w-3xl text-balance text-4xl font-semibold tracking-tight text-slate-100 sm:text-5xl md:text-6xl">
          Autonomous code review,{" "}
          <span className="bg-gradient-to-r from-indigo-400 to-violet-400 bg-clip-text text-transparent">
            built like a real engineer.
          </span>
        </h1>

        <p className="mx-auto mt-6 max-w-2xl text-balance text-base leading-relaxed text-slate-400 sm:text-lg">
          Noto reviews every pull request with a LangGraph multi-agent pipeline — security, bugs,
          performance, and style — with severity-ranked findings you can actually trust.
        </p>

        <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
          {token ? (
            <Link href="/dashboard">
              <Button size="lg" variant="primary">Open dashboard</Button>
            </Link>
          ) : (
            <>
              <Link href="/login">
                <Button size="lg" variant="primary">Get started free</Button>
              </Link>
              <Button size="lg" variant="secondary" onClick={handleGuest} disabled={loading}>
                {loading ? "Starting demo…" : "Try as guest"}
              </Button>
            </>
          )}
        </div>

        <p className="mt-5 text-xs text-slate-600">
          No credit card. Guest mode includes seeded demo data.
        </p>
      </div>
    </section>
  );
}
