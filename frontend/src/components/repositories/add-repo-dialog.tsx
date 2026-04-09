"use client";

import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { RepositoryCreate, RepositoryResponse } from "@/types/api";

interface AddRepoDialogProps {
  open: boolean;
  onClose: () => void;
  onAdded: (repo: RepositoryResponse) => void;
}

export function AddRepoDialog({ open, onClose, onAdded }: AddRepoDialogProps) {
  const [owner, setOwner] = useState("");
  const [repo, setRepo] = useState("");
  const [secret, setSecret] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const body: RepositoryCreate = {
        github_owner: owner.trim(),
        github_repo: repo.trim(),
        webhook_secret: secret.trim(),
      };
      const created = await api.post<RepositoryResponse>("/repositories", body);
      onAdded(created);
      setOwner("");
      setRepo("");
      setSecret("");
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add repository");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} title="Add Repository">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          id="owner"
          label="GitHub Owner"
          placeholder="octocat"
          value={owner}
          onChange={(e) => setOwner(e.target.value)}
          required
        />
        <Input
          id="repo"
          label="Repository Name"
          placeholder="hello-world"
          value={repo}
          onChange={(e) => setRepo(e.target.value)}
          required
        />
        <Input
          id="secret"
          label="Webhook Secret"
          placeholder="Leave blank to auto-generate"
          value={secret}
          onChange={(e) => setSecret(e.target.value)}
          error={error || undefined}
        />
        <div className="flex justify-end gap-3 pt-2">
          <Button type="button" variant="secondary" onClick={onClose} disabled={loading}>
            Cancel
          </Button>
          <Button type="submit" disabled={loading}>
            {loading ? "Adding…" : "Add Repository"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
