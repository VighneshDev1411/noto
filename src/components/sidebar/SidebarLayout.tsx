"use client";

import { Sidebar } from "./Sidebar";

interface SidebarLayoutProps {
  workspaceId: string;
  workspaceName: string;
  workspaceIcon: string;
  user: {
    name?: string | null;
    email?: string | null;
    image?: string | null;
  };
  children: React.ReactNode;
}

export function SidebarLayout({
  workspaceId,
  workspaceName,
  workspaceIcon,
  user,
  children,
}: SidebarLayoutProps) {
  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar
        workspaceId={workspaceId}
        workspaceName={workspaceName}
        workspaceIcon={workspaceIcon}
        user={user}
      />
      <main className="flex-1 overflow-y-auto bg-surface">{children}</main>
    </div>
  );
}
