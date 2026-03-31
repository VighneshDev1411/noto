"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { signOut } from "next-auth/react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const EMOJIS = [
  "📝", "🚀", "💡", "🎯", "📚", "🏠", "💼", "🎨",
  "🔬", "📊", "🌟", "🎵", "🌍", "🔥", "💎", "🧠",
  "📱", "🖥️", "⚡", "🌈", "🎮", "📸", "🎤", "✨",
];

export function NewWorkspaceForm() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [icon, setIcon] = useState("📝");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleCreate = async () => {
    if (!name.trim()) return;
    setLoading(true);
    setError("");

    try {
      const res = await fetch("/api/workspaces", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name.trim(), icon }),
      });

      if (res.status === 401) {
        signOut({ callbackUrl: "/login" });
        return;
      }

      if (!res.ok) {
        const data = await res.json().catch(() => null);
        setError(data?.error || `Failed to create workspace (${res.status})`);
        setLoading(false);
        return;
      }

      const workspace = await res.json();
      router.push(`/workspace/${workspace.id}`);
    } catch {
      setError("Something went wrong. Please try again.");
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-surface">
      <div className="w-full max-w-md space-y-6 rounded-xl bg-surface-container-lowest p-8 shadow-ambient">
        <div className="text-center">
          <h1 className="text-2xl font-bold tracking-tight text-on-surface">Create your workspace</h1>
          <p className="mt-2 text-sm text-on-surface-variant">
            A workspace is where all your pages and data live.
          </p>
        </div>

        <div className="space-y-4">
          <div>
            <label className="mb-2 block text-sm font-medium text-on-surface">
              Pick an icon
            </label>
            <div className="grid grid-cols-8 gap-2">
              {EMOJIS.map((emoji) => (
                <button
                  key={emoji}
                  onClick={() => setIcon(emoji)}
                  className={`flex h-10 w-10 items-center justify-center rounded-lg text-xl transition-all ${
                    icon === emoji
                      ? "bg-primary-container ring-2 ring-noto-primary"
                      : "hover:bg-surface-container"
                  }`}
                >
                  {emoji}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-on-surface">
              Workspace name
            </label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Personal, Work, Projects..."
              onKeyDown={(e) => e.key === "Enter" && handleCreate()}
              autoFocus
              className="bg-surface-container-highest focus:bg-surface-container-lowest focus:border-b-noto-primary"
            />
          </div>

          {error && (
            <p className="text-sm text-red-500">{error}</p>
          )}

          <Button
            className="w-full bg-gradient-to-r from-noto-primary to-noto-primary-dim text-on-primary hover:opacity-90"
            onClick={handleCreate}
            disabled={!name.trim() || loading}
          >
            {loading ? "Creating..." : "Create workspace"}
          </Button>
        </div>
      </div>
    </div>
  );
}
