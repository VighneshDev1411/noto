import { auth } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import { redirect } from "next/navigation";
import { SidebarLayout } from "@/components/sidebar/SidebarLayout";

export default async function MainLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = await auth();

  if (!session?.user?.id) {
    redirect("/login");
  }

  const memberships = await prisma.workspaceMember.findMany({
    where: { userId: session.user.id },
    include: { workspace: true },
    orderBy: { workspace: { createdAt: "desc" } },
  });

  if (memberships.length === 0) {
    redirect("/workspace/new");
  }

  const workspace = memberships[0].workspace;

  return (
    <SidebarLayout
      workspaceId={workspace.id}
      workspaceName={workspace.name}
      workspaceIcon={workspace.icon || "📝"}
      user={{
        name: session.user.name,
        email: session.user.email,
        image: session.user.image,
      }}
    >
      {children}
    </SidebarLayout>
  );
}
