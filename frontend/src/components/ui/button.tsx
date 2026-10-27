import { cn } from "@/lib/utils";
import { ButtonHTMLAttributes, forwardRef } from "react";

type Variant = "primary" | "secondary" | "dark" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
}

const variants = {
  primary: "bg-accent text-white border-transparent hover:bg-accent-hover",
  secondary: "bg-surface text-ink border-line-strong hover:bg-surface-muted",
  dark: "bg-ink text-white border-transparent hover:bg-ink/90",
  ghost: "bg-transparent text-ink-2 border-transparent hover:bg-bg hover:text-ink",
  danger: "bg-surface text-critical-fg border-line-strong hover:bg-critical-bg hover:border-critical-bg",
};

const sizes = {
  sm: "h-8 rounded-[10px] px-3 text-[13px]",
  md: "h-10 rounded-[12px] px-4 text-sm",
  lg: "min-h-11 rounded-[12px] px-[22px] py-3.5 text-[15px]",
};

export function buttonClasses(variant: Variant = "primary", size: Size = "md", className?: string): string {
  return cn(
    "inline-flex items-center justify-center gap-2 border font-medium transition-colors duration-200",
    "disabled:pointer-events-none disabled:opacity-50",
    variants[variant],
    sizes[size],
    className
  );
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", disabled, children, ...props }, ref) => (
    <button
      ref={ref}
      disabled={disabled}
      className={buttonClasses(variant, size, className)}
      {...props}
    >
      {children}
    </button>
  )
);
Button.displayName = "Button";
