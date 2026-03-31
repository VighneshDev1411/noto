export const runtime = "nodejs";

import { auth } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import { NextResponse } from "next/server";

interface PageWithChildren {
  id: string;
  title: string;
  icon: string | null;
  parentId: string | null;
  sortOrder: number;
  children: PageWithChildren[];
}

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const session = await auth();
  if (!session?.user?.id) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { id: workspaceId } = await params;

  const member = await prisma.workspaceMember.findUnique({
    where: {
      workspaceId_userId: { workspaceId, userId: session.user.id },
    },
  });

  if (!member) {
    return NextResponse.json({ error: "Forbidden" }, { status: 403 });
  }

  const pages = await prisma.page.findMany({
    where: { workspaceId, isArchived: false },
    select: {
      id: true,
      title: true,
      icon: true,
      parentId: true,
      sortOrder: true,
    },
    orderBy: { sortOrder: "asc" },
  });

  const pageMap = new Map<string, PageWithChildren>();
  const roots: PageWithChildren[] = [];

  for (const page of pages) {
    pageMap.set(page.id, { ...page, children: [] });
  }

  for (const page of pages) {
    const node = pageMap.get(page.id)!;
    if (page.parentId && pageMap.has(page.parentId)) {
      pageMap.get(page.parentId)!.children.push(node);
    } else {
      roots.push(node);
    }
  }

  return NextResponse.json(roots);
}
