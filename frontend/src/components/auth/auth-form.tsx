"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function AuthForm() {
  const { login, signup, loginAsGuest, backendStatus } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const backendWaking = backendStatus === "waking" || backendStatus === "unknown";

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await signup(email, password);
      }
      router.push("/dashboard");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Authentication failed";
      if (err instanceof DOMException && err.name === "AbortError") {
        setError("Request timed out — the server may still be starting. Please try again.");
      } else {
        setError(msg);
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleGuest() {
    setError("");
    setLoading(true);
    try {
      await loginAsGuest();
      router.push("/dashboard");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Guest login failed";
      if (err instanceof DOMException && err.name === "AbortError") {
        setError("Request timed out — the server may still be starting. Please try again.");
      } else {
        setError(msg);
      }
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
        <div className="flex items-center gap-2 rounded-md border border-amber-500/20 bg-amber-500/10 px-3 py-2 text-xs text-amber-300">
          <div className="h-3 w-3 animate-spin rounded-full border border-amber-400/30 border-t-amber-400" />
          Waking up the server — this may take up to 30 seconds on first visit
        </div>
      )}

      {backendStatus === "error" && (
        <div className="rounded-md border border-red-500/20 bg-red-500/10 px-3 py-2 text-xs text-red-300">
          Backend is unreachable. Login may fail — please try again in a moment.
        </div>
      )}

      {backendStatus === "ready" && !error && (
        <div className="rounded-md border border-emerald-500/20 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300">
          Server is ready
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          id="email"
          type="email"
          label="Email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoComplete="email"
        />
        <Input
          id="password"
          type="password"
          label="Password"
          placeholder="••••••••"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          autoComplete={mode === "login" ? "current-password" : "new-password"}
          error={error || undefined}
        />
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
            setError("");
          }}
          className="text-indigo-400 hover:text-indigo-300 hover:underline"
        >
          {mode === "login" ? "Sign up" : "Sign in"}
        </button>
      </p>
    </div>
  );
}
