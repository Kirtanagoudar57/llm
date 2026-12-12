import React from "react";
import { HealthResponse, NavSection } from "../../types/api";

interface HeaderProps {
  activeSection: NavSection;
  health: HealthResponse | null;
}

const SECTION_META: Record<NavSection, { title: string; subtitle: string }> = {
  chat: {
    title: "Chat Workspace",
    subtitle: "Prompt classification, dynamic model routing & isolated threads",
  },
  analytics: {
    title: "Cost Optimization & Performance Analytics",
    subtitle: "Adaptive routing spend vs GPT-OSS 120B baseline and latency telemetry",
  },
  memory: {
    title: "Conversation Memory Optimization",
    subtitle: "LangGraph context compression and PostgreSQL summary inspection",
  },
};

export const Header: React.FC<HeaderProps> = ({ activeSection, health }) => {
  const meta = SECTION_META[activeSection];

  return (
    <header className="app-topbar">
      <div className="topbar-title-group">
        <div>
          <div className="topbar-title">{meta.title}</div>
          <div className="topbar-sub">{meta.subtitle}</div>
        </div>
      </div>

      <div className="topbar-status-group">
        <span className="badge badge-mono" title="Local Ollama status">
          <span className={`status-dot ${health?.ollama?.online ? "online" : "offline"}`} />
          Ollama: {health ? (health.ollama.online ? (health.ollama.model_present ? "Ready" : "No Model") : "Offline") : "..."}
        </span>
        <span className="badge badge-mono" title="Groq cloud API status">
          <span className={`status-dot ${health?.groq?.configured ? "online" : "offline"}`} />
          Groq: {health ? (health.groq.configured ? "Configured" : "Missing Key") : "..."}
        </span>
      </div>
    </header>
  );
};
