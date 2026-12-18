import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldCheck, Lock, Mail } from "lucide-react";
import { TitanEmblem } from "../components/TitanEmblem";
import { useAppStore } from "../stores/appStore";
import api from "../services/api";

interface DemoAccount {
  email: string;
  role: string;
  password: string;
  label: string;
}

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState("admin@titan-ai.local");
  const [password, setPassword] = useState("titan123");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [demos, setDemos] = useState<DemoAccount[]>([]);
  const setAuth = useAppStore((s) => s.setAuth);
  const navigate = useNavigate();

  useEffect(() => {
    api.get("/auth/demo-accounts").then((r) => setDemos(r.data.accounts || [])).catch(() => {});
  }, []);

  const handleLogin = async (e?: React.FormEvent, overrideEmail?: string, overridePass?: string) => {
    if (e) e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post("/auth/login", {
        email: overrideEmail || email,
        password: overridePass || password,
      });
      setAuth(res.data.user, res.data.access_token);
      navigate("/");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Authentication failed. Ensure backend is running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 titan-grid-bg" style={{ backgroundColor: "var(--bg-primary)" }}>
      <div className="w-full max-w-md rounded-2xl p-6 md:p-8 titan-panel space-y-6">
        <div className="flex flex-col items-center text-center gap-2">
          <TitanEmblem size={64} />
          <h1 className="font-orbitron text-2xl font-bold tracking-[0.2em]">TITAN AI</h1>
          <p className="text-xs tracking-wider" style={{ color: "var(--text-muted)" }}>
            Predict the Unseen. Prevent the Unexpected.
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-lg text-xs border border-red-500/40 bg-red-500/10 text-red-400">
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label className="block text-xs mb-1" style={{ color: "var(--text-muted)" }}>
              Operator Email
            </label>
            <div className="flex items-center gap-2 px-3 py-2 rounded-lg border" style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}>
              <Mail className="w-4 h-4" style={{ color: "var(--text-muted)" }} />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="flex-1 bg-transparent text-sm outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs mb-1" style={{ color: "var(--text-muted)" }}>
              Access Key
            </label>
            <div className="flex items-center gap-2 px-3 py-2 rounded-lg border" style={{ backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }}>
              <Lock className="w-4 h-4" style={{ color: "var(--text-muted)" }} />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="flex-1 bg-transparent text-sm outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg font-orbitron text-xs font-semibold tracking-widest text-white transition-opacity hover:opacity-90 cursor-pointer"
            style={{ backgroundColor: "var(--accent-primary)" }}
          >
            {loading ? "AUTHENTICATING..." : "ACCESS COMMAND CENTER"}
          </button>
        </form>

        <div className="pt-4 border-t" style={{ borderColor: "var(--border-subtle)" }}>
          <div className="flex items-center gap-1.5 text-xs font-medium mb-2.5" style={{ color: "var(--accent-secondary)" }}>
            <ShieldCheck className="w-4 h-4" />
            <span>Quick Local Demo Access</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            {demos.map((d) => (
              <button
                key={d.email}
                type="button"
                onClick={() => handleLogin(undefined, d.email, d.password)}
                className="p-2 rounded-lg border text-left hover:bg-white/5 transition-colors cursor-pointer"
                style={{ borderColor: "var(--border-subtle)" }}
              >
                <div className="text-xs font-semibold truncate">{d.role}</div>
                <div className="text-[10px] truncate" style={{ color: "var(--text-muted)" }}>
                  {d.label}
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
