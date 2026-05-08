"use client";

import { create } from "zustand";

import { type User, api, getToken, setToken } from "./api";

interface AuthState {
  user: User | null;
  loading: boolean;
  loaded: boolean;
  loadMe: () => Promise<void>;
  loginWith: (token: string) => Promise<User>;
  logout: () => Promise<void>;
}

export const useAuth = create<AuthState>((set) => ({
  user: null,
  loading: false,
  loaded: false,

  loadMe: async () => {
    if (!getToken()) {
      set({ user: null, loaded: true });
      return;
    }
    set({ loading: true });
    try {
      const user = await api<User>("/api/auth/me");
      set({ user, loading: false, loaded: true });
    } catch {
      setToken(null);
      set({ user: null, loading: false, loaded: true });
    }
  },

  loginWith: async (token: string) => {
    setToken(token);
    const user = await api<User>("/api/auth/me");
    set({ user, loaded: true });
    return user;
  },

  logout: async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
    } catch {
      /* ignore */
    }
    setToken(null);
    set({ user: null });
  },
}));
