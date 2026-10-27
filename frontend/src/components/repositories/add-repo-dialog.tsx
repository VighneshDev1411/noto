"use client";

import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/alert";
import { api } from "@/lib/api";
import { errorMessage, fieldErrors } from "@/lib/errors";
import type { RepositoryCreate, RepositoryResponse } from "@/types/api";

interface AddRepoDialogProps {
  open: boolean;
  onClose: () => void;
  onAdded: (repo: RepositoryResponse) => void;
}

export function AddRepoDialog({ open, onClose, onAdded }: AddRepoDialogProps) {
  const [owner, setOwner] = useState("");
  const [repo, setRepo] = useState("");
  const [error, setError] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [attempt, setAttempt] = useState(0);
  const [loading, setLoading] = useState(false);

  function clearErrors() {
    setError("");
    setFields({});
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    clearErrors();
    setLoading(true);
    try {
      const body: RepositoryCreate = {
        github_owner: owner.trim(),
        github_repo: repo.trim(),
      };
      const created = await api.post<RepositoryResponse>("/repositories", body);
      onAdded(created);
      setOwner("");
      setRepo("");
      onClose();
    } catch (err) {
      const perField = fieldErrors(err);
      setFields(perField);
      setError(Object.keys(perField).length > 0 ? "" : errorMessage(err, "addRepo"));
      setAttempt((n) => n + 1);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} title="Add repository">
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <Input
          id="owner"
          label="GitHub owner"
          placeholder="octocat"
          value={owner}
          onChange={(e) => {
            setOwner(e.target.value);
            clearErrors();
          }}
          required
          error={fields.github_owner}
        />
        <Input
          id="repo"
          label="Repository name"
          placeholder="hello-world"
          value={repo}
          onChange={(e) => {
            setRepo(e.target.value);
            clearErrors();
          }}
          required
          error={fields.github_repo}
        />
        {error && <Alert key={attempt}>{error}</Alert>}
        <p className="text-[13px] text-ink-muted">
          A webhook will be automatically registered on this repository.
        </p>
        <div className="flex justify-end gap-3 pt-2">
          <Button type="button" variant="secondary" onClick={onClose} disabled={loading}>
            Cancel
          </Button>
          <Button type="submit" disabled={loading}>
            {loading ? "Adding…" : "Add repository"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
