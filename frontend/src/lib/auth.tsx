"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import { toApiError, toTransportError } from "@/lib/errors";

interface AuthState {
  token: string | null;
  isLoading: boolean;
}

type BackendStatus = "unknown" | "waking" | "ready" | "error";

interface AuthContextValue extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<void>;
  loginAsGuest: () => Promise<void>;
  logout: () => void;
  backendStatus: BackendStatus;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "";

function apiUrl(path: string): string {
  return `${API_BASE}/api/v1${path}`;
}

async function fetchWithTimeout(
  url: string,
  options: RequestInit,
  timeoutMs: number = 60000,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function fetchToken(path: string, body?: object): Promise<string> {
  let res: Response;
  try {
    res = await fetchWithTimeout(
      apiUrl(path),
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: body ? JSON.stringify(body) : undefined,
      },
      60000,
    );
  } catch (err) {
    throw toTransportError(err);
  }
  if (!res.ok) {
    throw await toApiError(res);
  }
  const data = (await res.json()) as { access_token: string };
  return data.access_token;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<AuthState>({ token: null, isLoading: true });
  const [backendStatus, setBackendStatus] = useState<BackendStatus>("unknown");

  useEffect(() => {
    const stored = localStorage.getItem("access_token");
    setState({ token: stored, isLoading: false });
  }, []);

  useEffect(() => {
    if (state.token) return;
    let cancelled = false;
    async function wakeBackend() {
      setBackendStatus("waking");
      for (let attempt = 0; attempt < 3; attempt++) {
        try {
          const res = await fetchWithTimeout(
            apiUrl("/health"),
            { method: "GET" },
            30000,
          );
          if (!cancelled && res.ok) {
            setBackendStatus("ready");
            return;
          }
        } catch {
          if (cancelled) return;
        }
      }
      if (!cancelled) setBackendStatus("error");
    }
    wakeBackend();
    return () => { cancelled = true; };
  }, [state.token]);

  const setToken = useCallback((token: string) => {
    localStorage.setItem("access_token", token);
    setState({ token, isLoading: false });
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const token = await fetchToken("/auth/login", { email, password });
    setToken(token);
  }, [setToken]);

  const signup = useCallback(async (email: string, password: string) => {
    const token = await fetchToken("/auth/signup", { email, password });
    setToken(token);
  }, [setToken]);

  const loginAsGuest = useCallback(async () => {
    const token = await fetchToken("/auth/guest");
    setToken(token);
  }, [setToken]);

  const logout = useCallback(() => {
    localStorage.removeItem("access_token");
    setState({ token: null, isLoading: false });
  }, []);

  return (
    <AuthContext.Provider value={{ ...state, login, signup, loginAsGuest, logout, backendStatus }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
