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
        <Button size="sm" variant="ghost" onClick={onRetry} className="text-xs text-red-200 hover:text-white">
          Try again
        </Button>
      }
    >
      {message}
    </Alert>
  );
}
