import { getValidSession } from "@/lib/session";
import { NewWorkspaceForm } from "@/components/workspace/NewWorkspaceForm";

export default async function NewWorkspacePage() {
  await getValidSession();

  return <NewWorkspaceForm />;
}
