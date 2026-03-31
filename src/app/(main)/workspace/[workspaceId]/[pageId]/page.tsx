import { auth } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import { redirect } from "next/navigation";
import { PageEditor } from "@/components/editor/PageEditor";

export default async function PageView({
  params,
}: {
  params: Promise<{ workspaceId: string; pageId: string }>;
}) {
  const session = await auth();
  const { workspaceId, pageId } = await params;

  if (!session?.user?.id) {
    redirect("/login");
  }

  const page = await prisma.page.findUnique({
    where: { id: pageId },
  });

  if (!page || page.workspaceId !== workspaceId) {
    redirect(`/workspace/${workspaceId}`);
  }

  let parsedContent = null;
  if (page.content) {
    try {
      parsedContent = JSON.parse(page.content);
    } catch {
      parsedContent = null;
    }
  }

  return (
    <PageEditor
      page={{
        id: page.id,
        title: page.title,
        icon: page.icon,
        coverImage: page.coverImage,
        content: parsedContent,
        workspaceId: page.workspaceId,
      }}
    />
  );
}
