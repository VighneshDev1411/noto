"use client";

import { UserMenu } from "@/components/layout/user-menu";

interface DashboardNavbarProps {
  title: string;
  children?: React.ReactNode;
}

export function DashboardNavbar({ title, children }: DashboardNavbarProps) {
  return (
    <header className="sticky top-0 z-10 flex h-14 min-h-14 items-center justify-between border-b border-slate-800 bg-[rgba(15,23,42,0.8)] px-6 backdrop-blur-sm">
      <h1 className="text-[15px] font-semibold text-slate-100">{title}</h1>
      <div className="flex items-center gap-3">
        {children}
        <UserMenu />
      </div>
    </header>
  );
}
