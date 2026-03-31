"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { useRouter, usePathname } from "next/navigation";
import {
  Search,
  Home,
  Settings,
  Plus,
  Trash2,
  ChevronsLeft,
  ChevronsRight,
  LogOut,
} from "lucide-react";
import { signOut } from "next-auth/react";
import { useSidebarStore } from "@/stores/sidebar";
import { PageItem } from "./PageItem";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

interface PageNode {
  id: string;
  title: string;
  icon: string | null;
  parentId: string | null;
  sortOrder: number;
  children: PageNode[];
}

interface SidebarProps {
  workspaceId: string;
  workspaceName: string;
  workspaceIcon: string;
  user: {
    name?: string | null;
    email?: string | null;
    image?: string | null;
  };
}

export function Sidebar({
  workspaceId,
  workspaceName,
  workspaceIcon,
  user,
}: SidebarProps) {
  const router = useRouter();
  const pathname = usePathname();
  const { collapsed, width, toggleCollapsed, setWidth } = useSidebarStore();
  const [pages, setPages] = useState<PageNode[]>([]);
  const resizing = useRef(false);

  const fetchPages = useCallback(async () => {
    const res = await fetch(`/api/workspaces/${workspaceId}/pages`);
    if (res.ok) {
      const data = await res.json();
      setPages(data);
    }
  }, [workspaceId]);

  useEffect(() => {
    fetchPages();
  }, [fetchPages]);

  const handleCreatePage = async (parentId?: string) => {
    const res = await fetch("/api/pages", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ workspaceId, parentId }),
    });
    const page = await res.json();
    fetchPages();
    router.push(`/workspace/${workspaceId}/${page.id}`);
  };

  const handleMouseDown = (e: React.MouseEvent) => {
    e.preventDefault();
    resizing.current = true;

    const handleMouseMove = (e: MouseEvent) => {
      if (resizing.current) {
        setWidth(e.clientX);
      }
    };

    const handleMouseUp = () => {
      resizing.current = false;
      document.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseup", handleMouseUp);
    };

    document.addEventListener("mousemove", handleMouseMove);
    document.addEventListener("mouseup", handleMouseUp);
  };

  if (collapsed) {
    return (
      <div className="flex h-full w-12 flex-col items-center bg-surface-container-low py-3">
        <button
          onClick={toggleCollapsed}
          className="rounded-md p-1.5 text-on-surface-variant hover:bg-surface-container-high"
        >
          <ChevronsRight size={16} />
        </button>
      </div>
    );
  }

  const pathParts = pathname.split("/");
  const currentPageId = pathParts[pathParts.length - 1];

  return (
    <div className="relative flex h-full" style={{ width }}>
      <div className="flex h-full w-full flex-col bg-surface-container-low">
        <div className="flex items-center justify-between px-3 py-2">
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button className="flex items-center gap-2 rounded-full px-3 py-1.5 text-sm font-semibold text-on-surface hover:bg-surface-container-high">
                <span>{workspaceIcon}</span>
                <span className="truncate">{workspaceName}</span>
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="shadow-ambient">
              <DropdownMenuItem onClick={() => router.push("/workspace/new")}>
                <Plus size={14} className="mr-2" />
                Create workspace
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
          <button
            onClick={toggleCollapsed}
            className="rounded-md p-1 text-on-surface-variant hover:bg-surface-container-high"
          >
            <ChevronsLeft size={16} />
          </button>
        </div>

        <div className="space-y-0.5 px-2 py-1">
          <button className="flex w-full items-center gap-2 rounded-full px-3 py-1.5 text-sm text-on-surface-variant hover:bg-surface-container-high">
            <Search size={16} />
            <span>Search</span>
            <span className="ml-auto text-xs text-outline-variant">&#8984;K</span>
          </button>
          <button
            onClick={() => router.push(`/workspace/${workspaceId}`)}
            className="flex w-full items-center gap-2 rounded-full px-3 py-1.5 text-sm text-on-surface-variant hover:bg-surface-container-high"
          >
            <Home size={16} />
            <span>Home</span>
          </button>
          <button className="flex w-full items-center gap-2 rounded-full px-3 py-1.5 text-sm text-on-surface-variant hover:bg-surface-container-high">
            <Settings size={16} />
            <span>Settings</span>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-2 py-2">
          <div className="mb-1 flex items-center justify-between px-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-on-surface-variant">
              Private
            </span>
            <button
              onClick={() => handleCreatePage()}
              className="rounded p-0.5 text-on-surface-variant hover:bg-surface-container-high"
            >
              <Plus size={14} />
            </button>
          </div>
          {pages.map((page) => (
            <PageItem
              key={page.id}
              page={page}
              level={0}
              workspaceId={workspaceId}
              activePageId={currentPageId}
              onCreateChild={handleCreatePage}
              onRefresh={fetchPages}
            />
          ))}
        </div>

        <div className="px-2 py-2">
          <button
            onClick={() =>
              router.push(`/workspace/${workspaceId}/trash`)
            }
            className="flex w-full items-center gap-2 rounded-full px-3 py-1.5 text-sm text-on-surface-variant hover:bg-surface-container-high"
          >
            <Trash2 size={16} />
            <span>Trash</span>
          </button>
          <div className="mt-2 flex items-center gap-2 px-3">
            <Avatar className="h-6 w-6">
              <AvatarImage src={user.image || undefined} />
              <AvatarFallback className="bg-surface-container-highest text-xs text-on-surface-variant">
                {user.name?.[0] || "U"}
              </AvatarFallback>
            </Avatar>
            <span className="flex-1 truncate text-xs text-on-surface-variant">
              {user.name || user.email}
            </span>
            <button
              onClick={() => signOut()}
              className="rounded p-1 text-on-surface-variant hover:bg-surface-container-high"
            >
              <LogOut size={14} />
            </button>
          </div>
        </div>
      </div>

      <div
        onMouseDown={handleMouseDown}
        className="absolute right-0 top-0 z-10 h-full w-1 cursor-col-resize hover:bg-noto-primary/30 active:bg-noto-primary/50"
      />
    </div>
  );
}
