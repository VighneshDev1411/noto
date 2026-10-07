"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Logo } from "@/components/brand/logo";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

const sections = [
  { href: "/#features", label: "Features" },
  { href: "/#how-it-works", label: "How it works" },
  { href: "https://github.com/VighneshDev1411/noto", label: "GitHub", external: true },
];

export function Navbar() {
  const { token, isLoading, loginAsGuest } = useAuth();
  const router = useRouter();
  const [scrolled, setScrolled] = useState(false);
  const [guestLoading, setGuestLoading] = useState(false);

  useEffect(() => {
    function onScroll() {
      setScrolled(window.scrollY > 8);
    }
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  async function handleGuest() {
    setGuestLoading(true);
    try {
      await loginAsGuest();
      router.push("/dashboard");
    } catch {
      setGuestLoading(false);
    }
  }

  return (
    <header
      className={cn(
        "sticky top-0 z-30 w-full border-b transition-colors duration-200",
        scrolled
          ? "border-slate-800/80 bg-slate-950/80 backdrop-blur-md"
          : "border-transparent bg-transparent",
      )}
    >
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
        <Logo href="/" size="md" />

        <nav className="hidden items-center gap-7 md:flex">
          {sections.map((s) => (
            <Link
              key={s.href}
              href={s.href}
              target={s.external ? "_blank" : undefined}
              rel={s.external ? "noopener noreferrer" : undefined}
              className="text-sm text-slate-400 transition-colors hover:text-slate-100"
            >
              {s.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          {isLoading ? (
            <div className="h-7 w-24 animate-pulse rounded bg-slate-800" />
          ) : token ? (
            <Link href="/dashboard">
              <Button variant="primary" size="sm">Open dashboard</Button>
            </Link>
          ) : (
            <>
              <Button variant="ghost" size="sm" onClick={handleGuest} disabled={guestLoading}>
                {guestLoading ? "Loading…" : "Try as guest"}
              </Button>
              <Link href="/login">
                <Button variant="primary" size="sm">Sign in</Button>
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
