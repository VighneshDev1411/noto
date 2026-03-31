import { auth } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import { redirect } from "next/navigation";

export default async function Home() {
  const session = await auth();

  if (!session?.user?.id) {
    redirect("/login");
  }

  const workspaces = await prisma.workspace.findMany({
    where: {
      members: {
        some: { userId: session.user.id },
      },
    },
    orderBy: { createdAt: "desc" },
    take: 1,
  });

  if (workspaces.length === 0) {
    redirect("/workspace/new");
  }

  redirect(`/workspace/${workspaces[0].id}`);
}
