/**
 * Zustand store for authentication state.
 */
import { create } from "zustand";
import { persist } from "zustand/middleware";
import { immer } from "zustand/middleware/immer";
import apiClient from "@/lib/api";

interface AuthState {
  accessToken:  string | null;
  refreshToken: string | null;
  userId:       string | null;
  isAuthenticated: boolean;

  login:   (email: string, password: string) => Promise<void>;
  logout:  () => void;
  setTokens: (access: string, refresh: string, userId: string) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    immer((set) => ({
      accessToken:     null,
      refreshToken:    null,
      userId:          null,
      isAuthenticated: false,

      setTokens: (access, refresh, userId) => {
        set((state) => {
          state.accessToken     = access;
          state.refreshToken    = refresh;
          state.userId          = userId;
          state.isAuthenticated = true;
        });
        localStorage.setItem("access_token",  access);
        localStorage.setItem("refresh_token", refresh);
      },

      login: async (email, password) => {
        const { data } = await apiClient.post("/auth/login", { email, password });
        set((state) => {
          state.accessToken     = data.access_token;
          state.refreshToken    = data.refresh_token;
          state.userId          = data.user_id;
          state.isAuthenticated = true;
        });
        localStorage.setItem("access_token",  data.access_token);
        localStorage.setItem("refresh_token", data.refresh_token);
      },

      logout: () => {
        set((state) => {
          state.accessToken     = null;
          state.refreshToken    = null;
          state.userId          = null;
          state.isAuthenticated = false;
        });
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        window.location.href = "/login";
      },
    })),
    {
      name: "clipper-auth",
      partialize: (state) => ({
        userId:          state.userId,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
