"use client";

import { useState, useCallback, useRef } from "react";
import { useEditorStore } from "@/stores/editor";

const GRADIENTS = [
  "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
  "linear-gradient(135deg, #f093fb 0%, #f5576c 100%)",
  "linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)",
  "linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)",
  "linear-gradient(135deg, #fa709a 0%, #fee140 100%)",
  "linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)",
  "linear-gradient(135deg, #fccb90 0%, #d57eeb 100%)",
  "linear-gradient(135deg, #e0c3fc 0%, #8ec5fc 100%)",
  "linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)",
  "linear-gradient(135deg, #667eea 0%, #f5576c 100%)",
];

interface PageData {
  id: string;
  title: string;
  icon: string | null;
  coverImage: string | null;
  content: unknown;
  workspaceId: string;
}

export function PageHeader({ page }: { page: PageData }) {
  const [title, setTitle] = useState(page.title);
  const [icon, setIcon] = useState(page.icon || "");
  const [coverImage, setCoverImage] = useState(page.coverImage);
  const [showCoverButton, setShowCoverButton] = useState(false);
  const { saving } = useEditorStore();
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const saveField = useCallback(
    (field: string, value: unknown) => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
      debounceRef.current = setTimeout(async () => {
        await fetch(`/api/pages/${page.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ [field]: value }),
        });
      }, 500);
    },
    [page.id]
  );

  const handleTitleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setTitle(e.target.value);
    saveField("title", e.target.value);
  };

  const handleAddCover = () => {
    const gradient = GRADIENTS[Math.floor(Math.random() * GRADIENTS.length)];
    setCoverImage(gradient);
    saveField("coverImage", gradient);
  };

  const handleRemoveCover = () => {
    setCoverImage(null);
    saveField("coverImage", null);
  };

  return (
    <div className="w-full">
      {coverImage ? (
        <div
          className="group relative h-[180px] w-full"
          style={{ background: coverImage }}
        >
          <div className="absolute bottom-2 right-2 flex gap-2 opacity-0 transition-opacity group-hover:opacity-100">
            <button
              onClick={handleAddCover}
              className="rounded-md bg-surface-container-lowest/80 px-3 py-1 text-xs font-medium text-on-surface shadow-ambient backdrop-blur-sm hover:bg-surface-container-lowest"
            >
              Change cover
            </button>
            <button
              onClick={handleRemoveCover}
              className="rounded-md bg-surface-container-lowest/80 px-3 py-1 text-xs font-medium text-on-surface shadow-ambient backdrop-blur-sm hover:bg-surface-container-lowest"
            >
              Remove
            </button>
          </div>
        </div>
      ) : (
        <div
          className="group relative h-12 w-full"
          onMouseEnter={() => setShowCoverButton(true)}
          onMouseLeave={() => setShowCoverButton(false)}
        >
          {showCoverButton && (
            <button
              onClick={handleAddCover}
              className="absolute right-4 top-2 rounded-md bg-surface-container px-3 py-1 text-xs font-medium text-on-surface-variant hover:bg-surface-container-high"
            >
              Add cover
            </button>
          )}
        </div>
      )}

      <div className="mx-auto w-full max-w-[900px] px-24 pt-4">
        <div className="mb-2">
          <input
            value={icon}
            onChange={(e) => {
              setIcon(e.target.value);
              saveField("icon", e.target.value || null);
            }}
            placeholder="Add icon"
            className="h-12 w-16 bg-transparent text-center text-4xl outline-none placeholder:text-outline-variant placeholder:text-2xl"
            maxLength={2}
          />
        </div>

        <input
          value={title}
          onChange={handleTitleChange}
          placeholder="Untitled"
          className="w-full bg-transparent text-4xl font-bold tracking-tight leading-[1.2] text-on-surface outline-none placeholder:text-outline-variant"
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              const editor = document.querySelector("[contenteditable]");
              if (editor instanceof HTMLElement) editor.focus();
            }
          }}
        />

        <div className="mt-1 h-4 text-xs text-on-surface-variant">
          {saving ? "Saving..." : ""}
        </div>
      </div>
    </div>
  );
}
