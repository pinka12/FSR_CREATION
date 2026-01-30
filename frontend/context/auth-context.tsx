"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { apiFetch } from "../lib/api";

type User = {
  id: string;
  name?: string;
  email?: string;
  creditsRemaining?: number;
};

type AuthState = {
  user: User | null;
  token: string | null;
  loading: boolean;
  setUser: (user: User | null) => void;
  setToken: (token: string | null) => void;
  setCredits: (credits: number) => void;
  refreshCredits: () => Promise<void>;
};

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const raw = localStorage.getItem("reportsaarthi.auth");
    if (raw) {
      try {
        const parsed = JSON.parse(raw) as { user: User; token: string };
        setUser(parsed.user);
        setToken(parsed.token);
      } catch {
        localStorage.removeItem("reportsaarthi.auth");
      }
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    if (user && token) {
      localStorage.setItem("reportsaarthi.auth", JSON.stringify({ user, token }));
    } else {
      localStorage.removeItem("reportsaarthi.auth");
    }
  }, [user, token]);

  const setCredits = (credits: number) => {
    setUser((prev) => (prev ? { ...prev, creditsRemaining: credits } : prev));
  };

  const refreshCredits = async () => {
    if (!user?.id || !token) return;
    const data = await apiFetch<{ user_id: string; remaining: number }>(
      `/users/${user.id}/credits`,
      { token }
    );
    setCredits(data.remaining);
  };

  const value = useMemo(
    () => ({ user, token, loading, setUser, setToken, setCredits, refreshCredits }),
    [user, token, loading]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}