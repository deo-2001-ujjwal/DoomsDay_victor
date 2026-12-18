import React, { useState } from "react";
import { Send, Bot } from "lucide-react";
import api from "../services/api";
import { TitanEmblem } from "../components/TitanEmblem";

const SUGGESTED_PROMPTS = [
  "Which machines are currently at risk?",
  "Why is machine M-102 critical?",
  "Which machine should receive maintenance first?",
  "What is our estimated financial exposure?",
  "Summarize today's anomalies",
  "Compare machine M-101 and M-104",
];

export const CopilotPage: React.FC = () => {
  const [messages, setMessages] = useState<Array<{ role: "user" | "assistant"; text: string; sources?: string[] }>>([
    {
      role: "assistant",
      text: "TITAN CORE online. Ask me about machine risks, anomaly summaries, maintenance priorities, financial exposure, or uploaded maintenance documents.",
      sources: ["TITAN CORE"],
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const sendQuery = async (q: string) => {
    if (!q.trim()) return;
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setInput("");
    setLoading(true);
    try {
      const res = await api.post("/knowledge/copilot", { query: q });
      setMessages((prev) => [...prev, { role: "assistant", text: res.data.answer, sources: res.data.sources }]);
    } catch {
      setMessages((prev) => [...prev, { role: "assistant", text: "Unable to query TITAN CORE backend." }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      <div className="flex items-center gap-3">
        <TitanEmblem size={42} spinning={loading} />
        <div>
          <h1 className="font-display text-2xl font-bold flex items-center gap-2">
            <span>TITAN CORE — AI Maintenance Copilot</span>
          </h1>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Deterministic database-grounded intelligence assistant (no hallucinated readings or costs).
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {SUGGESTED_PROMPTS.map((p) => (
          <button
            key={p}
            onClick={() => sendQuery(p)}
            className="text-xs px-3 py-1.5 rounded-full border hover:bg-white/5 cursor-pointer"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            {p}
          </button>
        ))}
      </div>

      <div className="titan-panel rounded-xl p-4 h-[420px] overflow-y-auto titan-scrollbar space-y-3">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className="max-w-[85%] rounded-xl p-3 text-xs whitespace-pre-wrap leading-relaxed border"
              style={
                m.role === "user"
                  ? { backgroundColor: "var(--accent-dark)", borderColor: "var(--border-glow)" }
                  : { backgroundColor: "var(--bg-primary)", borderColor: "var(--border-subtle)" }
              }
            >
              <div className="flex items-center gap-1.5 font-orbitron text-[10px] mb-1 opacity-75">
                <Bot className="w-3 h-3" />
                <span>{m.role === "user" ? "OPERATOR" : "TITAN CORE"}</span>
              </div>
              {m.text}
              {m.sources && m.sources.length > 0 && (
                <div className="mt-2 pt-1.5 border-t text-[10px] font-mono-tech opacity-70" style={{ borderColor: "var(--border-subtle)" }}>
                  Sources: {m.sources.join(", ")}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendQuery(input);
        }}
        className="flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask TITAN CORE about machines, anomalies, maintenance, or INR exposure..."
          className="flex-1 px-4 py-2.5 rounded-xl border text-xs outline-none"
          style={{ backgroundColor: "var(--bg-panel)", borderColor: "var(--border-subtle)" }}
        />
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2.5 rounded-xl text-xs font-semibold text-white flex items-center gap-1.5 cursor-pointer"
          style={{ backgroundColor: "var(--accent-primary)" }}
        >
          <Send className="w-4 h-4" />
          <span>Send</span>
        </button>
      </form>
    </div>
  );
};
