import { auth } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import { redirect } from "next/navigation";

export default async function WorkspacePage({
  params,
}: {
  params: Promise<{ workspaceId: string }>;
}) {
  const session = await auth();
  const { workspaceId } = await params;

  if (!session?.user?.id) {
    redirect("/login");
  }

  const firstPage = await prisma.page.findFirst({
    where: { workspaceId, isArchived: false, parentId: null },
    orderBy: { sortOrder: "asc" },
  });

  if (firstPage) {
    redirect(`/workspace/${workspaceId}/${firstPage.id}`);
  }

  const welcomeContent = [
    {
      type: "paragraph",
      content: [
        {
          type: "text",
          text: "This is your first page. Start writing, or use / to insert blocks.",
        },
      ],
    },
  ];

  const page = await prisma.page.create({
    data: {
      title: "Welcome to Noto",
      icon: "👋",
      workspaceId,
      createdById: session.user.id,
      content: JSON.stringify(welcomeContent),
    },
  });

  redirect(`/workspace/${workspaceId}/${page.id}`);
}
