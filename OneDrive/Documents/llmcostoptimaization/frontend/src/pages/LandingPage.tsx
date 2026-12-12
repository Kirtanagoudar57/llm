import React from "react";
import {
  GitBranch,
  Cpu,
  Database,
  DollarSign,
  ArrowRight,
  CheckCircle2,
  ShieldCheck,
} from "lucide-react";

interface LandingPageProps {
  onGoToAuth: (mode: "login" | "signup") => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({ onGoToAuth }) => {
  return (
    <div className="landing-page">
      <nav className="landing-nav">
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div className="brand-mark">
            <GitBranch size={18} />
          </div>
          <span style={{ fontWeight: 700, fontSize: "0.98rem" }}>
            Adaptive LLM Routing & Cost Optimization
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => onGoToAuth("login")}
          >
            Login
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onGoToAuth("signup")}
          >
            Get Started
            <ArrowRight size={15} />
          </button>
        </div>
      </nav>

      <section className="landing-hero">
        <span className="badge" style={{ marginBottom: 14 }}>
          Intelligent Model Routing & LangGraph Memory
        </span>
        <h1>Adaptive LLM Routing &amp; Cost Optimization</h1>
        <p>
          Intelligent Prompt Classification, Tiered Model Routing &amp; Memory
          Optimization. Reduce unnecessary cloud inference spend by routing each
          request to the smallest capable model while compressing multi-turn
          context automatically.
        </p>

        <div style={{ display: "flex", justifyContent: "center", gap: 12, flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-primary"
            style={{ padding: "11px 20px", fontSize: "0.95rem" }}
            onClick={() => onGoToAuth("signup")}
          >
            Get Started
            <ArrowRight size={16} />
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ padding: "11px 20px", fontSize: "0.95rem" }}
            onClick={() => onGoToAuth("login")}
          >
            Sign In to Workspace
          </button>
        </div>
      </section>

      <section className="landing-section">
        <div className="kpi-grid-3">
          <div className="saas-card">
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
              <Cpu size={18} color="var(--accent)" />
              <h2 className="saas-card-title">Tiered Complexity Routing</h2>
            </div>
            <p className="saas-card-subtitle" style={{ fontSize: "0.86rem", lineHeight: 1.6 }}>
              Every prompt is evaluated before inference and routed to Local
              Ollama (Llama 3.2 1B), Groq Medium (GPT-OSS 20B), or Groq High
              (GPT-OSS 120B).
            </p>
          </div>

          <div className="saas-card">
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
              <Database size={18} color="var(--tier-low)" />
              <h2 className="saas-card-title">LangGraph Memory Compression</h2>
            </div>
            <p className="saas-card-subtitle" style={{ fontSize: "0.86rem", lineHeight: 1.6 }}>
              Preserves facts and recent turns while progressively summarizing
              older messages via GPT-OSS 120B and persisting state in PostgreSQL.
            </p>
          </div>

          <div className="saas-card">
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
              <DollarSign size={18} color="var(--tier-med)" />
              <h2 className="saas-card-title">Transparent Cost Telemetry</h2>
            </div>
            <p className="saas-card-subtitle" style={{ fontSize: "0.86rem", lineHeight: 1.6 }}>
              Compares measured adaptive cost (including classifier &amp;
              summarizer spend) against an always-high GPT-OSS 120B baseline.
            </p>
          </div>
        </div>
      </section>

      <section className="landing-section">
        <div className="grid-2">
          <div className="saas-card">
            <h2 className="saas-card-title" style={{ marginBottom: 14 }}>
              How It Works
            </h2>
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {[
                ["1. Memory Retrieval", "LangGraph retrieves user-isolated summary and recent sliding-window messages from PostgreSQL."],
                ["2. Complexity Classification", "Groq GPT-OSS 20B classifies prompt reasoning requirements into LOW, MEDIUM, or HIGH."],
                ["3. Adaptive Model Routing", "Routes to Local Ollama (LOW) or Groq Cloud tiers (MEDIUM / HIGH) with automatic fallback."],
                ["4. Progressive Summarization", "When message history reaches threshold, older turns are compressed and persisted safely."],
              ].map(([step, desc]) => (
                <div key={step} style={{ display: "flex", gap: 10, alignItems: "flex-start" }}>
                  <CheckCircle2 size={16} color="var(--accent)" style={{ marginTop: 3, flexShrink: 0 }} />
                  <div>
                    <div style={{ fontWeight: 600, fontSize: "0.86rem" }}>{step}</div>
                    <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>{desc}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="saas-card">
            <h2 className="saas-card-title" style={{ marginBottom: 14 }}>
              Production Technology Stack
            </h2>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 16 }}>
              {[
                "FastAPI Backend",
                "React + TypeScript",
                "PostgreSQL",
                "LangGraph StateGraph",
                "Groq LPU (20B & 120B)",
                "Ollama (Llama 3.2 1B)",
                "JWT + bcrypt Auth",
                "SQLAlchemy ORM",
              ].map((tech) => (
                <span key={tech} className="badge">
                  {tech}
                </span>
              ))}
            </div>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 8,
                padding: "10px 12px",
                borderRadius: "var(--radius-md)",
                background: "var(--bg-canvas)",
                border: "1px solid var(--border-subtle)",
                fontSize: "0.82rem",
                color: "var(--text-secondary)",
              }}
            >
              <ShieldCheck size={16} color="var(--tier-low)" style={{ flexShrink: 0 }} />
              <span>
                Multi-user workspace isolation: every conversation, summary, and
                analytics record is scoped to the authenticated user via JWT.
              </span>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
