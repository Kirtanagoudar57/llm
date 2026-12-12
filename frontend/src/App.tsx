import React, { useCallback, useEffect, useState } from "react";
import { HealthResponse, NavSection, UserProfile } from "./types/api";
import { authService } from "./services/authService";
import { analyticsService } from "./services/analyticsService";
import { clearStoredSession, getAuthToken } from "./services/apiClient";
import { LandingPage } from "./pages/LandingPage";
import { AuthPage } from "./pages/AuthPage";
import { ChatPage } from "./pages/ChatPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { MemoryPage } from "./pages/MemoryPage";
import { Sidebar } from "./components/layout/Sidebar";
import { Header } from "./components/layout/Header";

type PublicView = "landing" | "login" | "signup";

export const App: React.FC = () => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [publicView, setPublicView] = useState<PublicView>("landing");
  const [activeSection, setActiveSection] = useState<NavSection>("chat");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [selectedConvId, setSelectedConvId] = useState<string | null>(null);

  const handleUnauthorized = useCallback(() => {
    clearStoredSession();
    setUser(null);
    setSelectedConvId(null);
    setPublicView("login");
  }, []);

  // Verify existing JWT on startup
  useEffect(() => {
    let active = true;
    const verify = async () => {
      const token = getAuthToken();
      if (!token) {
        if (active) setCheckingAuth(false);
        return;
      }
      try {
        const me = await authService.getMe(() => {
          if (active) handleUnauthorized();
        });
        if (active) {
          setUser(me);
          setActiveSection("chat");
        }
      } catch {
        if (active) handleUnauthorized();
      } finally {
        if (active) setCheckingAuth(false);
      }
    };
    verify();
    return () => {
      active = false;
    };
  }, [handleUnauthorized]);

  // Poll backend /health when logged in
  useEffect(() => {
    if (!user) return;
    let active = true;
    const poll = async () => {
      try {
        const res = await analyticsService.getHealth();
        if (active) setHealth(res);
      } catch {
        // ignore transient health poll errors
      }
    };
    poll();
    const timer = setInterval(poll, 30000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [user]);

  const handleAuthSuccess = (authedUser: UserProfile) => {
    // Clear any prior session thread before opening Chat Workspace
    localStorage.removeItem("current_conversation_id");
    localStorage.removeItem("cached_memory_summary");
    setSelectedConvId(null);
    setUser(authedUser);
    setActiveSection("chat");
  };

  const handleLogout = () => {
    authService.logout();
    setUser(null);
    setSelectedConvId(null);
    setPublicView("landing");
  };

  if (checkingAuth) {
    return (
      <div className="landing-page" style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div className="empty-state">
          <div className="spinner" style={{ width: 24, height: 24, marginBottom: 12 }} />
          <p>Verifying session...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    if (publicView === "login" || publicView === "signup") {
      return (
        <AuthPage
          initialMode={publicView}
          onBackToLanding={() => setPublicView("landing")}
          onAuthSuccess={handleAuthSuccess}
        />
      );
    }
    return <LandingPage onGoToAuth={(mode) => setPublicView(mode)} />;
  }

  return (
    <div className="app-shell">
      <Sidebar
        activeSection={activeSection}
        onNavigate={setActiveSection}
        user={user}
        onLogout={handleLogout}
      />

      <div className="app-main">
        <Header activeSection={activeSection} health={health} />

        <main className="page-content">
          {activeSection === "chat" && (
            <ChatPage
              onUnauthorized={handleUnauthorized}
              onConversationChanged={setSelectedConvId}
            />
          )}
          {activeSection === "analytics" && (
            <AnalyticsPage onUnauthorized={handleUnauthorized} />
          )}
          {activeSection === "memory" && (
            <MemoryPage
              onUnauthorized={handleUnauthorized}
              selectedConversationId={selectedConvId}
            />
          )}
        </main>
      </div>
    </div>
  );
};

export default App;
