import React from "react";
import {
  MessageSquare,
  BarChart3,
  Database,
  LogOut,
  GitBranch,
} from "lucide-react";
import { NavSection, UserProfile } from "../../types/api";

interface SidebarProps {
  activeSection: NavSection;
  onNavigate: (section: NavSection) => void;
  user: UserProfile;
  onLogout: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeSection,
  onNavigate,
  user,
  onLogout,
}) => {
  const navItems: { id: NavSection; label: string; icon: React.ReactNode }[] = [
    { id: "chat", label: "Chat", icon: <MessageSquare size={17} /> },
    { id: "analytics", label: "Cost & Performance", icon: <BarChart3 size={17} /> },
    { id: "memory", label: "Memory Optimization", icon: <Database size={17} /> },
  ];

  const initials = (user.full_name || user.username || "U")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <aside className="app-sidebar">
      <div>
        <div className="brand-row">
          <div className="brand-mark" aria-hidden="true">
            <GitBranch size={18} />
          </div>
          <div>
            <div className="brand-name">Adaptive Router</div>
            <div className="brand-sub">LLM Cost Optimization</div>
          </div>
        </div>

        <div className="nav-section-label">Workspace</div>
        <nav className="nav-list" aria-label="Primary navigation">
          {navItems.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${activeSection === item.id ? "active" : ""}`}
              onClick={() => onNavigate(item.id)}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          ))}
        </nav>
      </div>

      <div className="sidebar-footer">
        <div className="user-card">
          <div className="user-avatar">{initials}</div>
          <div className="user-meta">
            <div className="user-name">{user.full_name || user.username}</div>
            <div className="user-email">@{user.username}</div>
          </div>
        </div>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={onLogout}
          style={{ width: "100%" }}
        >
          <LogOut size={15} />
          <span>Sign Out</span>
        </button>
      </div>
    </aside>
  );
};
