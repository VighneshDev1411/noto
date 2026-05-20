"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth";

export function CTA() {
  const { token, loginAsGuest } = useAuth();
  const router = useRouter();
  const [loading, setLoading] = useState(false);

  async function handleGuest() {
    setLoading(true);
    try {
      await loginAsGuest();
      router.push("/dashboard");
    } catch {
      setLoading(false);
    }
  }

  return (
    <section className="border-t border-slate-900/80 py-24">
      <div className="mx-auto max-w-4xl px-6 text-center">
        <h2 className="text-3xl font-semibold tracking-tight text-slate-100 sm:text-4xl">
          Start reviewing in 60 seconds.
        </h2>
        <p className="mx-auto mt-4 max-w-xl text-base text-slate-400">
          Sign up free or jump in as a guest with seeded demo data. No credit card.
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
      </div>
    </section>
  );
}
