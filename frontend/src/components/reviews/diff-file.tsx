"use client";

import { Fragment, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Icon } from "@/components/ui/icon";
import { cn, severityColor } from "@/lib/utils";
import type { DiffFileData, ReviewCommentResponse } from "@/types/api";

interface DiffFileProps {
  file: DiffFileData;
  reviewId: string;
}

function FindingInline({ finding }: { finding: ReviewCommentResponse }) {
  return (
    <tr>
      <td colSpan={3} className="px-4 py-2">
        <div className={cn("rounded-xl px-4 py-3.5 font-sans", severityColor(finding.severity))}>
          <p className="mb-1 text-[13px] font-medium">
            <span className="capitalize">{finding.severity}</span>
            <span className="opacity-70"> · {finding.category}</span>
          </p>
          <p className="whitespace-pre-wrap text-sm text-ink">{finding.body}</p>
        </div>
      </td>
    </tr>
  );
}

export function DiffFile({ file }: DiffFileProps) {
  const [collapsed, setCollapsed] = useState(false);

  const findingsMap = new Map<number, ReviewCommentResponse[]>();
  for (const f of file.findings as ReviewCommentResponse[]) {
    const existing = findingsMap.get(f.line_number) ?? [];
    existing.push(f);
    findingsMap.set(f.line_number, existing);
  }

  let added = 0;
  let removed = 0;
  for (const hunk of file.hunks) {
    for (const line of hunk.lines) {
      if (line.type === "add") added += 1;
      else if (line.type === "delete") removed += 1;
    }
  }

  return (
    <section className="overflow-hidden rounded-2xl border border-line bg-surface">
      <button
        type="button"
        onClick={() => setCollapsed(!collapsed)}
        aria-expanded={!collapsed}
        className={cn(
          "flex w-full flex-wrap items-center gap-2.5 bg-surface-muted px-5 py-3.5 text-left transition-colors hover:bg-bg",
          !collapsed && "border-b border-track"
        )}
      >
        <Icon name="chevronRight" size={16} className={cn("text-ink-muted transition-transform", !collapsed && "rotate-90")} />
        <span className="min-w-0 break-all font-mono text-[13px] text-ink">{file.path}</span>
        <Badge className="capitalize">{file.status}</Badge>
        {file.findings.length > 0 && (
          <Badge variant="info">
            {file.findings.length} finding{file.findings.length > 1 ? "s" : ""}
          </Badge>
        )}
        <span className="ml-auto font-mono text-xs">
          <span className="text-success-fg">+{added}</span> <span className="text-critical-fg">−{removed}</span>
        </span>
      </button>

      {!collapsed && (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse font-mono text-[13px] leading-[1.8]">
            <tbody>
              {file.hunks.map((hunk, hi) =>
                hunk.lines.map((line, li) => {
                  const lineClass =
                    line.type === "add"
                      ? "bg-success-bg text-success-ink"
                      : line.type === "delete"
                        ? "bg-critical-bg text-critical-ink"
                        : "text-ink-2";
                  const findings = line.new_line ? findingsMap.get(line.new_line) : undefined;

                  return (
                    <Fragment key={`${hi}-${li}`}>
                      <tr className={lineClass}>
                        <td className="w-9 select-none pl-3 pr-1 text-right align-top text-ink-faint">{line.old_line ?? ""}</td>
                        <td className="w-9 select-none px-1 text-right align-top text-ink-faint">{line.new_line ?? ""}</td>
                        <td className="whitespace-pre px-4">
                          <span aria-hidden className="mr-2 select-none opacity-60">
                            {line.type === "add" ? "+" : line.type === "delete" ? "−" : " "}
                          </span>
                          {line.content}
                        </td>
                      </tr>
                      {findings?.map((f) => <FindingInline key={f.id} finding={f} />)}
                    </Fragment>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
