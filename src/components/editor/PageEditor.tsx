"use client";

import { PageHeader } from "./PageHeader";
import { Editor } from "./Editor";

interface PageData {
  id: string;
  title: string;
  icon: string | null;
  coverImage: string | null;
  content: unknown;
  workspaceId: string;
}

export function PageEditor({ page }: { page: PageData }) {
  return (
    <div className="flex h-full flex-col overflow-y-auto bg-surface">
      <PageHeader page={page} />
      <div className="mx-auto w-full max-w-[900px] px-24 pb-40">
        <Editor pageId={page.id} initialContent={page.content} />
      </div>
    </div>
  );
}
