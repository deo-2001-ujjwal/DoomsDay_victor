import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Cpu,
  Activity,
  GitBranch,
  AlertOctagon,
  Radar,
  BrainCircuit,
  FlaskConical,
  History,
  CalendarClock,
  IndianRupee,
  ClipboardList,
  Database,
  FileText,
  Bot,
  FileDown,
  Settings,
  BarChart3,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Bell,
  LogOut,
  Shield,
  Flame,
  Menu,
  X,
} from "lucide-react";
import { TitanEmblem } from "../components/TitanEmblem";
import { CommandPalette } from "../components/CommandPalette";
import { useAppStore } from "../stores/appStore";
import api from "../services/api";

const NAV_GROUPS = [
  {
    title: "COMMAND CENTER",
    items: [
      { num: "01", label: "Overview", path: "/", icon: LayoutDashboard },
      { num: "02", label: "Machine Explorer", path: "/machines", icon: Cpu },
      { num: "03", label: "Live Simulation", path: "/live-simulation", icon: Activity },
      { num: "04", label: "Factory Dependency Map", path: "/dependencies", icon: GitBranch },
    ],
  },
  {
    title: "INTELLIGENCE",
    items: [
      { num: "05", label: "Failure Prediction", path: "/predictions", icon: AlertOctagon },
      { num: "06", label: "Anomaly Detection", path: "/anomalies", icon: Radar },
      { num: "07", label: "Explainable AI", path: "/xai", icon: BrainCircuit },
      { num: "08", label: "What-If Laboratory", path: "/what-if", icon: FlaskConical },
      { num: "09", label: "Historical Failure Replay", path: "/replay", icon: History },
    ],
  },
  {
    title: "OPERATIONS",
    items: [
      { num: "10", label: "Maintenance Planner", path: "/maintenance", icon: CalendarClock },
      { num: "11", label: "Financial Intelligence", path: "/financial", icon: IndianRupee },
      { num: "12", label: "Work Orders", path: "/work-orders", icon: ClipboardList },
    ],
  },
  {
    title: "DATA AND KNOWLEDGE",
    items: [
      { num: "13", label: "Data Center", path: "/data-center", icon: Database },
      { num: "14", label: "Maintenance Documents", path: "/documents", icon: FileText },
      { num: "15", label: "AI Copilot", path: "/copilot", icon: Bot },
      { num: "16", label: "Reports", path: "/reports", icon: FileDown },
    ],
  },
  {
    title: "SYSTEM",
    items: [
      { num: "17", label: "Settings", path: "/settings", icon: Settings },
      { num: "18", label: "Model Performance", path: "/model-performance", icon: BarChart3 },
    ],
  },
];

export const MainLayout: React.FC = () => {
  const {
    theme,
    setTheme,
    user,
    logout,
    selectedFacilityId,
    setSelectedFacilityId,
    sidebarCollapsed,
    setSidebarCollapsed,
    setCommandPaletteOpen,
  } = useAppStore();

  const navigate = useNavigate();
  const [facilities, setFacilities] = useState<Array<{ id: number; name: string; code: string }>>([]);
  const [notifications, setNotifications] = useState<Array<{ id: number; title: string; message: string; severity: string; is_read: boolean; link?: string }>>([]);
  const [notifOpen, setNotifOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [clock, setClock] = useState(new Date().toLocaleTimeString());

  useEffect(() => {
    api.get("/dashboard/facilities").then((r) => setFacilities(r.data)).catch(() => {});
    api.get("/dashboard/notifications").then((r) => setNotifications(r.data)).catch(() => {});
    const iv = setInterval(() => setClock(new Date().toLocaleTimeString()), 1000);
    return () => clearInterval(iv);
  }, []);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <div className="min-h-screen flex titan-grid-bg" style={{ backgroundColor: "var(--bg-primary)", color: "var(--text-primary)" }}>
      <CommandPalette />

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-40 h-screen flex flex-col border-r transition-all duration-300 ${
          sidebarCollapsed ? "w-16" : "w-64"
        } ${mobileMenuOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}`}
        style={{
          backgroundColor: "var(--bg-secondary)",
          borderColor: "var(--border-subtle)",
        }}
      >
        <div className="h-14 flex items-center justify-between px-3 border-b" style={{ borderColor: "var(--border-subtle)" }}>
          <div className="flex items-center gap-2.5 overflow-hidden">
            <TitanEmblem size={30} />
            {!sidebarCollapsed && (
              <div>
                <div className="font-orbitron font-bold text-sm tracking-widest leading-none">TITAN AI</div>
                <div className="text-[9px] tracking-wider mt-0.5" style={{ color: "var(--text-muted)" }}>
                  PREDICTIVE INTEL
                </div>
              </div>
            )}
          </div>
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="hidden lg:block p-1 rounded hover:bg-white/5 cursor-pointer"
            style={{ color: "var(--text-muted)" }}
            title="Toggle Sidebar"
          >
            {sidebarCollapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
          </button>
          <button
            onClick={() => setMobileMenuOpen(false)}
            className="lg:hidden p-1 rounded hover:bg-white/5 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto titan-scrollbar py-3 px-2 space-y-4">
          {NAV_GROUPS.map((grp) => (
            <div key={grp.title}>
              {!sidebarCollapsed && (
                <div className="px-2.5 mb-1.5 text-[10px] font-semibold tracking-[0.15em]" style={{ color: "var(--text-muted)" }}>
                  {grp.title}
                </div>
              )}
              <div className="space-y-0.5">
                {grp.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.path}
                      to={item.path}
                      end={item.path === "/"}
                      onClick={() => setMobileMenuOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-xs font-medium transition-all ${
                          isActive ? "border" : "hover:bg-white/5 border border-transparent"
                        }`
                      }
                      style={({ isActive }) =>
                        isActive
                          ? {
                              backgroundColor: "var(--bg-panel)",
                              borderColor: "var(--border-glow)",
                              color: "var(--accent-secondary)",
                            }
                          : { color: "var(--text-primary)" }
                      }
                      title={item.label}
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      {!sidebarCollapsed && (
                        <span className="truncate">
                          <span className="font-mono-tech text-[10px] mr-1.5 opacity-60">{item.num}.</span>
                          {item.label}
                        </span>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navbar */}
        <header
          className="sticky top-0 z-30 h-14 px-4 flex items-center justify-between gap-3 border-b backdrop-blur-md"
          style={{
            backgroundColor: "rgba(10, 12, 14, 0.82)",
            borderColor: "var(--border-subtle)",
          }}
        >
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileMenuOpen(true)} className="lg:hidden p-1.5 rounded border" style={{ borderColor: "var(--border-subtle)" }}>
              <Menu className="w-4 h-4" />
            </button>

            <select
              value={selectedFacilityId ?? ""}
              onChange={(e) => setSelectedFacilityId(e.target.value ? Number(e.target.value) : null)}
              className="text-xs px-2.5 py-1.5 rounded-md border outline-none cursor-pointer"
              style={{
                backgroundColor: "var(--bg-panel)",
                borderColor: "var(--border-subtle)",
                color: "var(--text-primary)",
              }}
            >
              <option value="">All Facilities (24 Assets)</option>
              {facilities.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.name}
                </option>
              ))}
            </select>

            <button
              onClick={() => setCommandPaletteOpen(true)}
              className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-md border text-xs cursor-pointer hover:bg-white/5"
              style={{
                backgroundColor: "var(--bg-panel)",
                borderColor: "var(--border-subtle)",
                color: "var(--text-muted)",
              }}
            >
              <Search className="w-3.5 h-3.5" />
              <span>Search modules or machines...</span>
              <kbd className="font-mono-tech text-[10px] px-1.5 py-0.5 rounded bg-white/10">Ctrl+K</kbd>
            </button>
          </div>

          <div className="flex items-center gap-2.5">
            <span
              className="hidden xl:inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-[11px] font-mono-tech border"
              style={{
                borderColor: "rgba(245, 158, 11, 0.4)",
                backgroundColor: "rgba(245, 158, 11, 0.1)",
                color: "#FBBF24",
              }}
            >
              DEMO / SYNTHETIC DATA
            </span>

            <span className="hidden sm:inline font-mono-tech text-xs" style={{ color: "var(--text-muted)" }}>
              {clock}
            </span>

            {/* STARK | DOOM Theme Switcher */}
            <div
              className="flex items-center p-0.5 rounded-lg border text-[11px] font-orbitron font-semibold"
              style={{ backgroundColor: "var(--bg-panel)", borderColor: "var(--border-subtle)" }}
            >
              <button
                onClick={() => setTheme("stark")}
                className={`flex items-center gap-1 px-2.5 py-1 rounded-md transition-all cursor-pointer ${
                  theme === "stark" ? "text-white shadow" : "opacity-60 hover:opacity-100"
                }`}
                style={theme === "stark" ? { backgroundColor: "#E1062C" } : {}}
              >
                <Flame className="w-3 h-3" />
                <span className="hidden sm:inline">STARK</span>
              </button>
              <button
                onClick={() => setTheme("doom")}
                className={`flex items-center gap-1 px-2.5 py-1 rounded-md transition-all cursor-pointer ${
                  theme === "doom" ? "text-black shadow" : "opacity-60 hover:opacity-100"
                }`}
                style={theme === "doom" ? { backgroundColor: "#00C878" } : {}}
              >
                <Shield className="w-3 h-3" />
                <span className="hidden sm:inline">DOOM</span>
              </button>
            </div>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => setNotifOpen(!notifOpen)}
                className="relative p-1.5 rounded-md border hover:bg-white/5 cursor-pointer"
                style={{ borderColor: "var(--border-subtle)" }}
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-red-500 text-white text-[10px] flex items-center justify-center font-bold">
                    {unreadCount}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div
                  className="absolute right-0 mt-2 w-80 rounded-xl p-3 titan-panel z-50"
                >
                  <div className="text-xs font-semibold mb-2">Notifications</div>
                  <div className="space-y-2 max-h-64 overflow-y-auto titan-scrollbar">
                    {notifications.map((n) => (
                      <div
                        key={n.id}
                        onClick={() => {
                          api.post(`/dashboard/notifications/${n.id}/read`).catch(() => {});
                          setNotifications((prev) => prev.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
                          if (n.link) navigate(n.link);
                          setNotifOpen(false);
                        }}
                        className="p-2 rounded border text-xs cursor-pointer hover:bg-white/5"
                        style={{ borderColor: "var(--border-subtle)" }}
                      >
                        <div className="font-semibold">{n.title}</div>
                        <div className="text-[11px] mt-0.5" style={{ color: "var(--text-muted)" }}>
                          {n.message}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* User & Logout */}
            <div className="flex items-center gap-2 pl-2 border-l" style={{ borderColor: "var(--border-subtle)" }}>
              <div className="hidden md:block text-right leading-tight">
                <div className="text-xs font-medium">{user?.full_name || "Guest"}</div>
                <div className="text-[10px]" style={{ color: "var(--accent-secondary)" }}>
                  {user?.role || "Viewer"}
                </div>
              </div>
              <button
                onClick={() => {
                  logout();
                  navigate("/login");
                }}
                className="p-1.5 rounded-md border hover:bg-white/5 cursor-pointer"
                style={{ borderColor: "var(--border-subtle)" }}
                title="Sign Out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          </div>
        </header>

        {/* Page View */}
        <main className="flex-1 p-4 md:p-6 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
