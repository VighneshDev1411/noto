import Link from "next/link";
import { Logo } from "@/components/brand/logo";
import { cn } from "@/lib/utils";

const GITHUB_URL = "https://github.com/VighneshDev1411/noto";

const columns = [
  {
    title: "Product",
    links: [
      { label: "Features", href: "/#features" },
      { label: "How it works", href: "/#how-it-works" },
      { label: "Dashboard", href: "/dashboard" },
    ],
  },
  {
    title: "Resources",
    links: [
      { label: "GitHub", href: GITHUB_URL, external: true },
      { label: "Roadmap", href: `${GITHUB_URL}/blob/main/ROADMAP.md`, external: true },
      { label: "MCP server", href: `${GITHUB_URL}#mcp-server`, external: true },
    ],
  },
  {
    title: "Company",
    links: [
      { label: "About", href: "/#features" },
      { label: "Contact", href: "mailto:vigneshpathak14@gmail.com", external: true },
    ],
  },
];

interface FooterProps {
  variant?: "full" | "compact";
  className?: string;
}

export function Footer({ variant = "full", className }: FooterProps) {
  const year = new Date().getFullYear();

  if (variant === "compact") {
    return (
      <footer className={cn("border-t border-slate-800/70 bg-slate-950/40 px-6 py-3", className)}>
        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
          <span>© {year} Noto</span>
          <div className="flex items-center gap-4">
            <Link href={GITHUB_URL} target="_blank" rel="noopener noreferrer" className="hover:text-slate-300">
              GitHub
            </Link>
            <Link href="/" className="hover:text-slate-300">Home</Link>
          </div>
        </div>
      </footer>
    );
  }

  return (
    <footer className={cn("border-t border-slate-800/70 bg-slate-950", className)}>
      <div className="mx-auto max-w-6xl px-6 py-12">
        <div className="grid gap-10 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
          <div>
            <Logo href="/" size="md" />
            <p className="mt-4 max-w-xs text-sm leading-relaxed text-slate-500">
              Autonomous code reviews on every pull request. Multi-agent reasoning, evaluation-driven quality, cost-aware by design.
            </p>
          </div>

          {columns.map((col) => (
            <div key={col.title}>
              <h3 className="text-[11px] font-semibold uppercase tracking-[0.12em] text-slate-400">
                {col.title}
              </h3>
              <ul className="mt-4 space-y-2.5">
                {col.links.map((link) => (
                  <li key={link.href}>
                    <Link
                      href={link.href}
                      target={link.external ? "_blank" : undefined}
                      rel={link.external ? "noopener noreferrer" : undefined}
                      className="text-sm text-slate-500 transition-colors hover:text-slate-200"
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="mt-12 flex flex-col items-start justify-between gap-3 border-t border-slate-800/70 pt-6 text-xs text-slate-500 md:flex-row md:items-center">
          <span>© {year} Noto. Built for engineers who care about their code.</span>
          <div className="flex items-center gap-5">
            <Link href={GITHUB_URL} target="_blank" rel="noopener noreferrer" className="hover:text-slate-300">
              GitHub
            </Link>
            <span className="text-slate-700">·</span>
            <span>v0.1</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
