"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Alert } from "@/components/ui/alert";
import { errorMessage, fieldErrors, type ErrorContext } from "@/lib/errors";

export function AuthForm() {
  const { login, signup, loginAsGuest, backendStatus } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [attempt, setAttempt] = useState(0);
  const [loading, setLoading] = useState(false);

  function clearErrors() {
    setError("");
    setFields({});
  }

  function showError(err: unknown, context: ErrorContext) {
    const perField = fieldErrors(err);
    setFields(perField);
    setError(Object.keys(perField).length > 0 ? "" : errorMessage(err, context));
    setAttempt((n) => n + 1);
  }

  const backendWaking = backendStatus === "waking" || backendStatus === "unknown";

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    clearErrors();
    setLoading(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await signup(email, password);
      }
      router.push("/dashboard");
    } catch (err) {
      showError(err, mode);
    } finally {
      setLoading(false);
    }
  }

  async function handleGuest() {
    clearErrors();
    setLoading(true);
    try {
      await loginAsGuest();
      router.push("/dashboard");
    } catch (err) {
      showError(err, "guest");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="w-full max-w-sm space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Code Review AI</h1>
        <p className="mt-1 text-sm text-slate-400">
          {mode === "login" ? "Sign in to your account" : "Create a new account"}
        </p>
      </div>

      {backendWaking && (
        <Alert
          variant="warning"
          icon={<span className="block h-3.5 w-3.5 animate-spin rounded-full border border-amber-400/30 border-t-amber-400" />}
        >
          Waking up the server. This can take up to 30 seconds on the first visit.
        </Alert>
      )}

      {backendStatus === "error" && !error && (
        <Alert variant="warning">We can&apos;t reach the server right now. Signing in may fail, so try again in a moment.</Alert>
      )}

      {backendStatus === "ready" && !error && <Alert variant="success">Server is ready</Alert>}

      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          id="email"
          type="email"
          label="Email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => {
            setEmail(e.target.value);
            if (error || fields.email) clearErrors();
          }}
          required
          autoComplete="email"
          error={fields.email}
        />
        <Input
          id="password"
          type="password"
          label="Password"
          placeholder="••••••••"
          value={password}
          onChange={(e) => {
            setPassword(e.target.value);
            if (error || fields.password) clearErrors();
          }}
          required
          autoComplete={mode === "login" ? "current-password" : "new-password"}
          error={fields.password}
        />
        {error && <Alert key={attempt}>{error}</Alert>}
        <Button type="submit" className="w-full" disabled={loading}>
          {loading ? "Loading…" : mode === "login" ? "Sign in" : "Create account"}
        </Button>
      </form>

      <div className="relative">
        <div className="absolute inset-0 flex items-center">
          <div className="w-full border-t border-slate-800" />
        </div>
        <div className="relative flex justify-center text-xs">
          <span className="bg-slate-950 px-2 text-slate-500">or</span>
        </div>
      </div>

      <Button variant="secondary" className="w-full" onClick={handleGuest} disabled={loading}>
        Continue as Guest
      </Button>

      <p className="text-center text-xs text-slate-500">
        {mode === "login" ? "Don't have an account? " : "Already have an account? "}
        <button
          type="button"
          onClick={() => {
            setMode(mode === "login" ? "signup" : "login");
            clearErrors();
          }}
          className="text-indigo-400 hover:text-indigo-300 hover:underline"
        >
          {mode === "login" ? "Sign up" : "Sign in"}
        </button>
      </p>
    </div>
  );
}
