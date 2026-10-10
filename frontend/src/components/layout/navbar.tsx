"use client";

import Link from "next/link";
import { Logo } from "@/components/brand/logo";
import { useAuth } from "@/lib/auth";

const sections = [
  { href: "/#features", label: "Features" },
  { href: "/#how-it-works", label: "How it works" },
  { href: "https://github.com/VighneshDev1411/noto", label: "GitHub", external: true },
];

const pill = "rounded-full px-3.5 py-2.5 text-sm text-ink-2 transition-colors duration-200 hover:bg-surface hover:text-ink";

export function Navbar() {
  const { token, isLoading } = useAuth();

  return (
    <header className="sticky top-0 z-10 border-b border-line bg-bg/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-content flex-wrap items-center justify-between gap-4 px-6 py-4 max-md:px-4">
        <Logo href="/" />

        <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
          {sections.map((s) => (
            <Link
              key={s.href}
              href={s.href}
              target={s.external ? "_blank" : undefined}
              rel={s.external ? "noopener noreferrer" : undefined}
              className={pill}
            >
              {s.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-1.5">
          {isLoading ? (
            <div className="h-10 w-32 animate-pulse rounded-full bg-track" />
          ) : token ? (
            <Link href="/dashboard" className="rounded-full bg-ink px-4 py-2.5 text-sm font-medium text-bg transition-colors hover:bg-ink/90">
              Open dashboard
            </Link>
          ) : (
            <>
              <Link href="/login" className={pill}>
                Sign in
              </Link>
              <Link href="/signup" className="rounded-full bg-ink px-4 py-2.5 text-sm font-medium text-bg transition-colors hover:bg-ink/90">
                Get started
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
