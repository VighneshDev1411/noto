"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

interface AuthState {
  token: string | null;
  isLoading: boolean;
}

interface AuthContextValue extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<void>;
  loginAsGuest: () => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

async function fetchToken(path: string, body?: object): Promise<string> {
  const res = await fetch(`/api/v1${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
    credentials: "include",
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || "Authentication failed");
  }
  const data = (await res.json()) as { access_token: string };
  return data.access_token;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<AuthState>({ token: null, isLoading: true });

  useEffect(() => {
    const stored = localStorage.getItem("access_token");
    setState({ token: stored, isLoading: false });
  }, []);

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
    <AuthContext.Provider value={{ ...state, login, signup, loginAsGuest, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
