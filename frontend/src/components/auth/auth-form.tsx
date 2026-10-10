"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Alert } from "@/components/ui/alert";
import { Icon, Spinner } from "@/components/ui/icon";
import { errorMessage, fieldErrors, type ErrorContext } from "@/lib/errors";

const copy = {
  login: {
    title: "Welcome back",
    sub: "Sign in to your dashboard or continue as a guest.",
    submit: "Sign in",
    loading: "Signing in…",
    switchText: "Don't have an account? ",
    switchLabel: "Sign up",
    switchHref: "/signup",
  },
  signup: {
    title: "Create your account",
    sub: "Start reviewing pull requests in under a minute.",
    submit: "Create account",
    loading: "Creating account…",
    switchText: "Already have an account? ",
    switchLabel: "Sign in",
    switchHref: "/login",
  },
};

export function AuthForm({ initialMode = "login" }: { initialMode?: "login" | "signup" }) {
  const { login, signup, loginAsGuest, backendStatus } = useAuth();
  const router = useRouter();
  const [mode] = useState<"login" | "signup">(initialMode);
  const [guestLoading, setGuestLoading] = useState(false);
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
    setGuestLoading(true);
    try {
      await loginAsGuest();
      router.push("/dashboard");
    } catch (err) {
      showError(err, "guest");
    } finally {
      setLoading(false);
      setGuestLoading(false);
    }
  }

  const text = copy[mode];
  const statusBox = "flex items-start gap-2.5 rounded-xl px-3.5 py-3 text-sm leading-snug motion-safe:animate-alert-in";

  return (
    <>
      <div className="flex flex-col gap-1.5">
        <h1 className="text-[32px] font-medium leading-tight tracking-[-0.03em] text-ink">{text.title}</h1>
        <p className="text-ink-2">{text.sub}</p>
      </div>

      {backendWaking && (
        <div role="status" className={`${statusBox} bg-high-bg text-high-ink`}>
          <Spinner className="mt-0.5 h-3.5 w-3.5 border-[1.5px]" />
          Waking up the server. This can take up to 30 seconds on the first visit.
        </div>
      )}

      {backendStatus === "error" && !error && (
        <div role="status" className={`${statusBox} bg-high-bg text-high-ink`}>
          <Icon name="alertCircle" size={16} className="mt-0.5" />
          We can&apos;t reach the server right now. Signing in may fail, so try again in a moment.
        </div>
      )}

      {backendStatus === "ready" && !error && (
        <div role="status" className={`${statusBox} items-center bg-success-bg text-success-ink`}>
          <span className="h-2 w-2 rounded-full bg-success-dot" />
          Server is ready
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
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
        {error && (
          <Alert key={attempt} className="border-critical-bg">
            {error}
          </Alert>
        )}
        <Button type="submit" className="mt-1 h-12 w-full" disabled={loading}>
          {loading && !guestLoading && <Spinner className="h-4 w-4" />}
          {loading && !guestLoading ? text.loading : text.submit}
        </Button>
      </form>

      <div className="flex items-center gap-3 text-[13px] text-ink-muted">
        <span className="h-px flex-1 bg-line" />
        or
        <span className="h-px flex-1 bg-line" />
      </div>

      <Button variant="secondary" className="h-12 w-full" onClick={handleGuest} disabled={loading}>
        {guestLoading ? <Spinner className="h-4 w-4" /> : <Icon name="user" size={16} />}
        Continue as guest
      </Button>

      <p className="text-center text-sm text-ink-2">
        {text.switchText}
        <Link href={text.switchHref} className="rounded font-medium text-accent hover:text-accent-hover">
          {text.switchLabel}
        </Link>
      </p>
    </>
  );
}
