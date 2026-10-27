import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";

interface LoadErrorProps {
  message: string;
  onRetry: () => void;
  className?: string;
}

export function LoadError({ message, onRetry, className }: LoadErrorProps) {
  return (
    <Alert
      className={className}
      action={
        <Button size="sm" variant="ghost" onClick={onRetry} className="text-critical-ink hover:bg-surface/60 hover:text-critical-ink">
          Try again
        </Button>
      }
    >
      {message}
    </Alert>
  );
}
