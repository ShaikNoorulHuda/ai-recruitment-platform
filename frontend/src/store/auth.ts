"use client";

import { create } from "zustand";

import { api, clearToken, hasToken, setToken } from "@/lib/api";
import type { User } from "@/lib/types";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string, remember: boolean) => Promise<void>;
  logout: () => void;
  fetchMe: () => Promise<void>;
  setUser: (u: User) => void;
}

export const useAuth = create<AuthState>((set) => ({
  user: null,
  loading: true,
  login: async (email, password, remember) => {
    const res = await api.post<{ access_token: string; user: User }>("/api/auth/login-json", {
      email,
      password,
    });
    setToken(res.access_token, remember);
    set({ user: res.user, loading: false });
  },
  logout: () => {
    clearToken();
    set({ user: null });
  },
  fetchMe: async () => {
    if (!hasToken()) {
      set({ user: null, loading: false });
      return;
    }
    try {
      const user = await api.get<User>("/api/auth/me");
      set({ user, loading: false });
    } catch {
      set({ user: null, loading: false });
    }
  },
  setUser: (user) => set({ user }),
}));
