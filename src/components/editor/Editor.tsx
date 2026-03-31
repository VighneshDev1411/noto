"use client";

import { useCallback, useRef } from "react";
import { BlockNoteEditor, PartialBlock } from "@blocknote/core";
import { useCreateBlockNote } from "@blocknote/react";
import { BlockNoteView } from "@blocknote/mantine";
import "@blocknote/mantine/style.css";
import { useEditorStore } from "@/stores/editor";

interface EditorProps {
  pageId: string;
  initialContent: unknown;
}

export function Editor({ pageId, initialContent }: EditorProps) {
  const { setSaving } = useEditorStore();
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const editor: BlockNoteEditor = useCreateBlockNote({
    initialContent: initialContent
      ? (initialContent as PartialBlock[])
      : undefined,
  });

  const handleChange = useCallback(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    setSaving(true);

    debounceRef.current = setTimeout(async () => {
      const content = editor.document;
      await fetch(`/api/pages/${pageId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
      });
      setSaving(false);
    }, 1000);
  }, [editor, pageId, setSaving]);

  return (
    <div className="-ml-12">
      <BlockNoteView
        editor={editor}
        onChange={handleChange}
        theme="light"
      />
    </div>
  );
}
