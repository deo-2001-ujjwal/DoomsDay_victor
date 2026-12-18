import { create } from "zustand";

export type ThemeMode = "stark" | "doom";

export interface UserInfo {
  id: number;
  email: string;
  full_name: string;
  role: "Administrator" | "Maintenance Engineer" | "Plant Manager" | "Viewer";
}

interface AppState {
  theme: ThemeMode;
  setTheme: (theme: ThemeMode) => void;
  toggleTheme: () => void;

  user: UserInfo | null;
  token: string | null;
  setAuth: (user: UserInfo, token: string) => void;
  logout: () => void;

  selectedFacilityId: number | null;
  setSelectedFacilityId: (id: number | null) => void;

  sidebarCollapsed: boolean;
  setSidebarCollapsed: (v: boolean) => void;

  reducedMotion: boolean;
  setReducedMotion: (v: boolean) => void;

  commandPaletteOpen: boolean;
  setCommandPaletteOpen: (v: boolean) => void;

  alertThreshold: number;
  setAlertThreshold: (v: number) => void;
}

const savedTheme = (localStorage.getItem("titan_theme") as ThemeMode) || "stark";
const savedToken = localStorage.getItem("titan_token");
const savedUserRaw = localStorage.getItem("titan_user");
const savedUser = savedUserRaw ? (JSON.parse(savedUserRaw) as UserInfo) : null;

document.documentElement.setAttribute("data-theme", savedTheme);

export const useAppStore = create<AppState>((set) => ({
  theme: savedTheme,
  setTheme: (theme) => {
    localStorage.setItem("titan_theme", theme);
    document.documentElement.setAttribute("data-theme", theme);
    set({ theme });
  },
  toggleTheme: () =>
    set((state) => {
      const next: ThemeMode = state.theme === "stark" ? "doom" : "stark";
      localStorage.setItem("titan_theme", next);
      document.documentElement.setAttribute("data-theme", next);
      return { theme: next };
    }),

  user: savedUser,
  token: savedToken,
  setAuth: (user, token) => {
    localStorage.setItem("titan_token", token);
    localStorage.setItem("titan_user", JSON.stringify(user));
    set({ user, token });
  },
  logout: () => {
    localStorage.removeItem("titan_token");
    localStorage.removeItem("titan_user");
    set({ user: null, token: null });
  },

  selectedFacilityId: null,
  setSelectedFacilityId: (id) => set({ selectedFacilityId: id }),

  sidebarCollapsed: false,
  setSidebarCollapsed: (v) => set({ sidebarCollapsed: v }),

  reducedMotion: window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  setReducedMotion: (v) => set({ reducedMotion: v }),

  commandPaletteOpen: false,
  setCommandPaletteOpen: (v) => set({ commandPaletteOpen: v }),

  alertThreshold: 0.5,
  setAlertThreshold: (v) => set({ alertThreshold: v }),
}));
