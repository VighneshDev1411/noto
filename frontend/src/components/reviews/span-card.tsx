import type { SpanDTO } from "@/types/api";

function Block({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5">
      <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-ink-muted">{label}</span>
      <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded-xl bg-surface-muted px-4 py-3 font-mono text-xs leading-relaxed text-ink-2">
        {children}
      </pre>
    </div>
  );
}

export function SpanDetails({ span }: { span: SpanDTO }) {
  const inputPreview = (span.input_payload?.preview as string | undefined) ?? "";
  const outputPreview = (span.output_payload?.preview as string | undefined) ?? "";
  const hasAttributes = span.attributes && Object.keys(span.attributes).length > 0;
  const empty = !span.error_message && !inputPreview && !outputPreview && !hasAttributes;

  return (
    <div className="flex flex-col gap-3">
      {span.error_message && (
        <p className="rounded-xl bg-critical-bg px-4 py-3 text-sm text-critical-ink">{span.error_message}</p>
      )}
      {inputPreview && <Block label="Input">{inputPreview}</Block>}
      {outputPreview && <Block label="Output">{outputPreview}</Block>}
      {hasAttributes && <Block label="Attributes">{JSON.stringify(span.attributes, null, 2)}</Block>}
      {empty && <p className="text-sm text-ink-muted">No payload recorded for this span.</p>}
    </div>
  );
}
