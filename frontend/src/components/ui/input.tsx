import { cn } from "@/lib/utils";
import { forwardRef, InputHTMLAttributes } from "react";
import { Icon } from "@/components/ui/icon";

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, label, error, id, ...props }, ref) => (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={id} className="text-sm font-medium text-ink">
          {label}
        </label>
      )}
      <input
        id={id}
        ref={ref}
        aria-invalid={error ? true : undefined}
        aria-describedby={error && id ? `${id}-error` : undefined}
        className={cn(
          "h-[46px] rounded-xl border bg-surface px-3.5 text-[15px] text-ink transition-colors",
          "placeholder:text-ink-muted",
          "focus:outline-none focus:ring-[3px]",
          "disabled:cursor-not-allowed disabled:opacity-50",
          error
            ? "border-critical-fg focus:border-critical-fg focus:ring-critical-bg"
            : "border-line-strong focus:border-accent focus:ring-accent-soft",
          className
        )}
        {...props}
      />
      {error && (
        <p
          id={id ? `${id}-error` : undefined}
          className="flex items-center gap-1.5 text-[13px] text-critical-fg motion-safe:animate-alert-in"
        >
          <Icon name="alertCircle" size={14} />
          {error}
        </p>
      )}
    </div>
  )
);
Input.displayName = "Input";
