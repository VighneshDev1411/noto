"use client";

import { useRouter } from "next/navigation";
import { ChevronRight, Plus, MoreHorizontal, Trash2 } from "lucide-react";
import { useSidebarStore } from "@/stores/sidebar";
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

interface PageItemProps {
  page: PageNode;
  level: number;
  workspaceId: string;
  activePageId: string;
  onCreateChild: (parentId: string) => void;
  onRefresh: () => void;
}

const MAX_DEPTH = 5;

export function PageItem({
  page,
  level,
  workspaceId,
  activePageId,
  onCreateChild,
  onRefresh,
}: PageItemProps) {
  const router = useRouter();
  const { expandedPageIds, togglePage } = useSidebarStore();
  const isExpanded = expandedPageIds.has(page.id);
  const isActive = activePageId === page.id;
  const hasChildren = page.children.length > 0;

  const handleArchive = async (e: React.MouseEvent) => {
    e.stopPropagation();
    await fetch(`/api/pages/${page.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ isArchived: true }),
    });
    onRefresh();
  };

  return (
    <div>
      <div
        className={`group flex items-center rounded-md py-0.5 text-sm hover:bg-surface-container ${
          isActive
            ? "bg-primary-container text-on-primary-container font-medium rounded-full"
            : "text-on-surface-variant"
        }`}
        style={{ paddingLeft: `${level * 12 + 8}px` }}
      >
        <button
          onClick={(e) => {
            e.stopPropagation();
            togglePage(page.id);
          }}
          className={`mr-0.5 rounded p-0.5 hover:bg-surface-container-high ${
            !hasChildren && level < MAX_DEPTH ? "invisible" : ""
          }`}
        >
          <ChevronRight
            size={14}
            className={`transition-transform ${isExpanded ? "rotate-90" : ""}`}
          />
        </button>

        <button
          onClick={() =>
            router.push(`/workspace/${workspaceId}/${page.id}`)
          }
          className="flex flex-1 items-center gap-1.5 truncate py-0.5"
        >
          <span className="flex-shrink-0 text-sm">
            {page.icon || "📄"}
          </span>
          <span className="truncate">{page.title || "Untitled"}</span>
        </button>

        <div className="flex items-center opacity-0 group-hover:opacity-100">
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button className="rounded p-0.5 hover:bg-surface-container-high">
                <MoreHorizontal size={14} />
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="shadow-ambient">
              <DropdownMenuItem onClick={handleArchive}>
                <Trash2 size={14} className="mr-2" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
          {level < MAX_DEPTH && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onCreateChild(page.id);
              }}
              className="rounded p-0.5 hover:bg-surface-container-high"
            >
              <Plus size={14} />
            </button>
          )}
        </div>
      </div>

      {isExpanded &&
        hasChildren &&
        page.children.map((child) => (
          <PageItem
            key={child.id}
            page={child}
            level={level + 1}
            workspaceId={workspaceId}
            activePageId={activePageId}
            onCreateChild={onCreateChild}
            onRefresh={onRefresh}
          />
        ))}
    </div>
  );
}
