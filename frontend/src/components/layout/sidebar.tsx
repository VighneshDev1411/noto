"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Logo } from "@/components/brand/logo";
import { Icon, type IconName } from "@/components/ui/icon";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

const navItems: { href: string; label: string; icon: IconName }[] = [
  { href: "/dashboard", label: "Overview", icon: "home" },
  { href: "/dashboard/reviews", label: "Reviews", icon: "reviews" },
  { href: "/dashboard/repositories", label: "Repositories", icon: "folder" },
  { href: "/dashboard/metrics", label: "Metrics", icon: "chart" },
];

function decodeIdentity(token: string | null): { email: string | null; isGuest: boolean } {
  if (!token) return { email: null, isGuest: false };
  try {
    const payload = JSON.parse(atob(token.split(".")[1] ?? ""));
    const email: string | undefined = payload?.email ?? payload?.sub;
    const isGuest = Boolean(payload?.is_guest) || (email?.startsWith("guest_") ?? false);
    return { email: email ?? null, isGuest };
  } catch {
    return { email: null, isGuest: false };
  }
}

export function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const { token, logout } = useAuth();
  const [open, setOpen] = useState(false);

  const { email, isGuest } = decodeIdentity(token);
  const name = isGuest ? "Guest" : email ?? "Account";
  const initial = (isGuest ? "G" : email?.[0] ?? "A").toUpperCase();

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  function handleLogout() {
    logout();
    router.push("/");
  }

  return (
    <aside className="z-20 flex shrink-0 flex-col border-line bg-surface max-md:sticky max-md:top-0 max-md:border-b md:sticky md:top-0 md:h-screen md:w-[232px] md:gap-6 md:border-r md:px-3.5 md:py-5">
      <div className="flex items-center justify-between max-md:px-4 max-md:py-3 md:px-2">
        <Logo href="/dashboard" />
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          aria-controls="dashboard-nav"
          aria-label={open ? "Close menu" : "Open menu"}
          className="rounded-[10px] p-2 text-ink-2 transition-colors hover:bg-bg hover:text-ink md:hidden"
        >
          <Icon name={open ? "close" : "menu"} size={20} />
        </button>
      </div>

      <div
        id="dashboard-nav"
        className={cn(
          "flex flex-1 flex-col gap-6 max-md:gap-3 max-md:px-3.5 max-md:pb-4",
          open ? "max-md:flex" : "max-md:hidden"
        )}
      >
        <nav aria-label="Dashboard" className="flex flex-col gap-0.5">
          {navItems.map((item) => {
            const isActive = item.href === "/dashboard" ? pathname === "/dashboard" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive ? "page" : undefined}
                className={cn(
                  "flex items-center gap-2.5 rounded-[10px] px-3 py-2.5 text-sm transition-colors duration-200",
                  isActive ? "bg-accent-soft font-medium text-accent" : "text-ink-2 hover:bg-bg hover:text-ink"
                )}
              >
                <Icon name={item.icon} size={18} />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="mt-auto flex items-center gap-2.5 rounded-xl bg-bg p-3">
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-line text-[13px] font-medium text-ink-2">
            {initial}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-[13px] font-medium text-ink">{name}</p>
            <p className="truncate text-xs text-ink-muted">{isGuest ? "Demo workspace" : "Personal workspace"}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            aria-label="Sign out"
            title="Sign out"
            className="rounded-lg p-1.5 text-ink-muted transition-colors hover:bg-surface hover:text-ink"
          >
            <Icon name="logout" size={16} />
          </button>
        </div>
      </div>
    </aside>
  );
}
