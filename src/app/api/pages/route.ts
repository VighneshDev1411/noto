export const runtime = "nodejs";

import { auth } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import { NextResponse } from "next/server";

export async function POST(req: Request) {
  const session = await auth();
  if (!session?.user?.id) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { workspaceId, parentId, title, icon } = await req.json();

  const member = await prisma.workspaceMember.findUnique({
    where: {
      workspaceId_userId: { workspaceId, userId: session.user.id },
    },
  });

  if (!member) {
    return NextResponse.json({ error: "Forbidden" }, { status: 403 });
  }

  const maxSort = await prisma.page.aggregate({
    where: { workspaceId, parentId: parentId || null, isArchived: false },
    _max: { sortOrder: true },
  });

  const page = await prisma.page.create({
    data: {
      title: title || "Untitled",
      icon,
      workspaceId,
      parentId: parentId || null,
      createdById: session.user.id,
      sortOrder: (maxSort._max.sortOrder ?? 0) + 1,
    },
  });

  return NextResponse.json(page);
}
