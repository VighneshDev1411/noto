import { getValidSession } from "@/lib/session";
import { prisma } from "@/lib/prisma";
import { redirect } from "next/navigation";
import { PageEditor } from "@/components/editor/PageEditor";

export default async function PageView({
  params,
}: {
  params: Promise<{ workspaceId: string; pageId: string }>;
}) {
  await getValidSession();
  const { workspaceId, pageId } = await params;

  const page = await prisma.page.findUnique({
    where: { id: pageId },
  });

  if (!page || page.workspaceId !== workspaceId) {
    redirect(`/workspace/${workspaceId}`);
  }

  return (
    <PageEditor
      page={{
        id: page.id,
        title: page.title,
        icon: page.icon,
        coverImage: page.coverImage,
        content: page.content,
        workspaceId: page.workspaceId,
      }}
    />
  );
}
