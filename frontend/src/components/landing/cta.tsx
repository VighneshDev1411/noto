"use client";

import Link from "next/link";
import { buttonClasses } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { useAuth } from "@/lib/auth";

export function CTA() {
  const { token } = useAuth();

  return (
    <section className="mx-auto max-w-content px-6 pb-[104px] max-md:px-4 max-md:pb-[72px]">
      <div className="flex flex-wrap items-center justify-between gap-8 rounded-5xl bg-surface-tint p-[clamp(40px,6vw,80px)] max-sm:p-7">
        <div className="flex max-w-[560px] flex-col gap-3.5">
          <h2 className="text-[42px] font-medium leading-[1.1] tracking-[-0.03em] text-ink max-md:text-[32px]">
            Start reviewing in <span className="font-serif font-normal italic text-accent">sixty</span> seconds.
          </h2>
          <p className="text-[15px] text-ink-2">Sign up free or jump in as a guest with seeded demo data. No credit card.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link href={token ? "/dashboard" : "/signup"} className={buttonClasses("dark", "lg")}>
                {token ? "Open dashboard" : "Get started free"}
              </Link>
          <a href="https://github.com/VighneshDev1411/noto" target="_blank" rel="noopener noreferrer" className={buttonClasses("secondary", "lg")}>
            <Icon name="github" size={16} />
              View on GitHub
          </a>
        </div>
      </div>
    </section>
  );
}
