import { cn } from "@/lib/utils";

export type AlertVariant = "error" | "warning" | "success" | "info";

const styles: Record<AlertVariant, { box: string; icon: string }> = {
  error: { box: "border-red-500/25 bg-red-500/10 text-red-200", icon: "text-red-400" },
  warning: { box: "border-amber-500/25 bg-amber-500/10 text-amber-200", icon: "text-amber-400" },
  success: { box: "border-emerald-500/25 bg-emerald-500/10 text-emerald-200", icon: "text-emerald-400" },
  info: { box: "border-indigo-500/25 bg-indigo-500/10 text-indigo-200", icon: "text-indigo-400" },
};

export function AlertIcon({ variant, className }: { variant: AlertVariant; className?: string }) {
  const common = {
    viewBox: "0 0 20 20",
    fill: "currentColor",
    "aria-hidden": true,
    className: cn("h-4 w-4 shrink-0", className),
  };
  if (variant === "success") {
    return (
      <svg {...common}>
        <path
          fillRule="evenodd"
          d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.857-9.809a.75.75 0 00-1.214-.882l-3.483 4.79-1.88-1.88a.75.75 0 10-1.06 1.061l2.5 2.5a.75.75 0 001.137-.089l4-5.5z"
          clipRule="evenodd"
        />
      </svg>
    );
  }
  if (variant === "info") {
    return (
      <svg {...common}>
        <path
          fillRule="evenodd"
          d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a.75.75 0 000 1.5h.253a.25.25 0 01.244.304l-.459 2.066A1.75 1.75 0 0010.747 15H11a.75.75 0 000-1.5h-.253a.25.25 0 01-.244-.304l.459-2.066A1.75 1.75 0 009.253 9H9z"
          clipRule="evenodd"
        />
      </svg>
    );
  }
  if (variant === "warning") {
    return (
      <svg {...common}>
        <path
          fillRule="evenodd"
          d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 5a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 5zm0 9a1 1 0 100-2 1 1 0 000 2z"
          clipRule="evenodd"
        />
      </svg>
    );
  }
  return (
    <svg {...common}>
      <path
        fillRule="evenodd"
        d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-8-5a.75.75 0 01.75.75v4.5a.75.75 0 01-1.5 0v-4.5A.75.75 0 0110 5zm0 10a1 1 0 100-2 1 1 0 000 2z"
        clipRule="evenodd"
      />
    </svg>
  );
}

interface AlertProps {
  variant?: AlertVariant;
  children: React.ReactNode;
  action?: React.ReactNode;
  icon?: React.ReactNode;
  className?: string;
}

export function Alert({ variant = "error", children, action, icon, className }: AlertProps) {
  const style = styles[variant];
  return (
    <div
      role={variant === "error" ? "alert" : "status"}
      aria-live={variant === "error" ? "assertive" : "polite"}
      className={cn(
        "flex items-start gap-2.5 rounded-lg border px-3 py-2.5 text-[13px] leading-snug",
        variant === "error" ? "motion-safe:animate-alert-error-in" : "motion-safe:animate-alert-in",
        style.box,
        className
      )}
    >
      <span className={cn("mt-px", style.icon)}>{icon ?? <AlertIcon variant={variant} />}</span>
      <div className="min-w-0 flex-1">{children}</div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
