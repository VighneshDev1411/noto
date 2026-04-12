"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { severityColor } from "@/lib/utils";
import type { DiffFileData, ReviewCommentResponse } from "@/types/api";

interface DiffFileProps {
  file: DiffFileData;
  reviewId: string;
}

function FindingInline({ finding }: { finding: ReviewCommentResponse }) {
  return (
    <tr>
      <td colSpan={3} className="px-0 py-0">
        <div className="mx-4 my-1 rounded-lg border border-slate-700 bg-slate-800/50 p-3">
          <div className="mb-1 flex items-center gap-2">
            <Badge variant="default" className={severityColor(finding.severity)}>
              {finding.severity}
            </Badge>
            <span className="text-xs text-slate-500">{finding.category}</span>
          </div>
          <p className="text-xs text-slate-300 whitespace-pre-wrap">{finding.body}</p>
        </div>
      </td>
    </tr>
  );
}

export function DiffFile({ file, reviewId }: DiffFileProps) {
  const [collapsed, setCollapsed] = useState(false);

  const findingsMap = new Map<number, ReviewCommentResponse[]>();
  for (const f of file.findings as ReviewCommentResponse[]) {
    const existing = findingsMap.get(f.line_number) ?? [];
    existing.push(f);
    findingsMap.set(f.line_number, existing);
  }

  return (
    <div className="rounded-xl border border-slate-800 overflow-hidden">
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="flex w-full items-center gap-2 bg-slate-900/80 px-4 py-2.5 text-left transition-colors hover:bg-slate-800/50"
      >
        <svg
          className={`h-3.5 w-3.5 text-slate-500 transition-transform ${collapsed ? "" : "rotate-90"}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
        </svg>
        <span className="font-mono text-sm text-slate-300">{file.path}</span>
        <Badge variant="default" className="text-[10px]">{file.status}</Badge>
        {file.findings.length > 0 && (
          <Badge variant="warning" className="text-[10px]">{file.findings.length} finding{file.findings.length > 1 ? "s" : ""}</Badge>
        )}
      </button>

      {!collapsed && (
        <div className="overflow-x-auto">
          <table className="w-full text-xs font-mono">
            <tbody>
              {file.hunks.map((hunk, hi) =>
                hunk.lines.map((line, li) => {
                  const lineClass =
                    line.type === "add"
                      ? "bg-emerald-500/10 text-emerald-400"
                      : line.type === "delete"
                        ? "bg-red-500/10 text-red-400"
                        : "text-slate-400";

                  const findings = line.new_line ? findingsMap.get(line.new_line) : undefined;

                  return (
                    <tr key={`${hi}-${li}`} className="group">
                      <td className="w-10 select-none px-2 py-0 text-right text-slate-600 align-top">
                        {line.old_line ?? ""}
                      </td>
                      <td className="w-10 select-none px-2 py-0 text-right text-slate-600 align-top">
                        {line.new_line ?? ""}
                      </td>
                      <td className={`px-3 py-0 whitespace-pre ${lineClass}`}>
                        {line.content}
                      </td>
                      {findings?.map((f) => (
                        <FindingInline key={f.id} finding={f} />
                      ))}
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
