import { getValidSession } from "@/lib/session";
import { prisma } from "@/lib/prisma";
import { redirect } from "next/navigation";

export default async function WorkspacePage({
  params,
}: {
  params: Promise<{ workspaceId: string }>;
}) {
  const session = await getValidSession();
  const { workspaceId } = await params;

  const firstPage = await prisma.page.findFirst({
    where: { workspaceId, isArchived: false, parentId: null },
    orderBy: { sortOrder: "asc" },
  });

  if (firstPage) {
    redirect(`/workspace/${workspaceId}/${firstPage.id}`);
  }

  const page = await prisma.page.create({
    data: {
      title: "Welcome to Noto",
      icon: "👋",
      workspaceId,
      createdById: session.user.id,
      content: [
        {
          type: "paragraph",
          content: [
            {
              type: "text",
              text: "This is your first page. Start writing, or use / to insert blocks.",
            },
          ],
        },
      ],
    },
  });

  redirect(`/workspace/${workspaceId}/${page.id}`);
}
