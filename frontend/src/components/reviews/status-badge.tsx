import { Badge } from "@/components/ui/badge";

const statusVariants: Record<string, "status_completed" | "status_failed" | "status_running" | "status_pending"> = {
  completed: "status_completed",
  failed: "status_failed",
  running: "status_running",
  pending: "status_pending",
};

export function StatusBadge({ status }: { status: string }) {
  const variant = statusVariants[status] ?? "status_pending";
  return <Badge variant={variant} className="capitalize">{status}</Badge>;
}
