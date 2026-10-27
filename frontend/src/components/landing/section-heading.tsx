import { Eyebrow } from "@/components/ui/mono-label";

export function SectionHeading({ eyebrow, title, id }: { eyebrow: string; title: React.ReactNode; id?: string }) {
  return (
    <div className="flex max-w-[720px] flex-col gap-3.5">
      <Eyebrow>{eyebrow}</Eyebrow>
      <h2 id={id} className="text-[42px] font-medium leading-[1.1] tracking-[-0.03em] text-ink max-md:text-[32px]">
        {title}
      </h2>
    </div>
  );
}
