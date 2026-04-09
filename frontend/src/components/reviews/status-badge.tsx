import { Badge } from "@/components/ui/badge";
import { statusColor } from "@/lib/utils";

export function StatusBadge({ status }: { status: string }) {
  const colorClass = statusColor(status);
  let variant: "success" | "error" | "info" | "warning" | "default" = "default";
  if (status === "completed") variant = "success";
  else if (status === "failed") variant = "error";
  else if (status === "running") variant = "info";
  else if (status === "pending") variant = "warning";

  return <Badge variant={variant}>{status}</Badge>;
}
