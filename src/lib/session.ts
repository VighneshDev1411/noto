import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";

export async function getValidSession() {
  const session = await auth();

  if (!session?.user?.id) {
    redirect("/api/auth/signout?callbackUrl=/login");
  }

  return session as typeof session & {
    user: { id: string; name: string | null; email: string; image?: string | null };
  };
}
