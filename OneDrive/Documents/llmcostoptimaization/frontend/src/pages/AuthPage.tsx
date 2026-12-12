import React, { useState } from "react";
import { Eye, EyeOff, ArrowLeft, GitBranch } from "lucide-react";
import { authService } from "../services/authService";
import { UserProfile } from "../types/api";

interface AuthPageProps {
  initialMode: "login" | "signup";
  onBackToLanding: () => void;
  onAuthSuccess: (user: UserProfile) => void;
}

export const AuthPage: React.FC<AuthPageProps> = ({
  initialMode,
  onBackToLanding,
  onAuthSuccess,
}) => {
  const [mode, setMode] = useState<"login" | "signup">(initialMode);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Login fields
  const [identifier, setIdentifier] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [showLoginPwd, setShowLoginPwd] = useState(false);

  // Signup fields
  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [signupPassword, setSignupPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showSignupPwd, setShowSignupPwd] = useState(false);

  const switchMode = (next: "login" | "signup") => {
    setError(null);
    setMode(next);
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const cleanId = identifier.trim();
    if (!cleanId || !loginPassword) {
      setError("Please enter both your email/username and password.");
      return;
    }

    setLoading(true);
    try {
      const res = await authService.login(cleanId, loginPassword);
      onAuthSuccess(res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleSignup = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const cleanName = fullName.trim();
    const cleanUser = username.trim();
    const cleanEmail = email.trim();

    if (!cleanName || !cleanUser || !cleanEmail || !signupPassword) {
      setError("All fields are required.");
      return;
    }
    if (signupPassword.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }
    if (signupPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);
    try {
      await authService.register(cleanName, cleanUser, cleanEmail, signupPassword);
      const loginRes = await authService.login(cleanUser, signupPassword);
      onAuthSuccess(loginRes.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="landing-page" style={{ padding: "24px 16px" }}>
      <div style={{ maxWidth: 420, margin: "0 auto" }}>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={onBackToLanding}
          style={{ marginBottom: 8 }}
        >
          <ArrowLeft size={15} />
          Back to overview
        </button>
      </div>

      <div className="auth-card" style={{ marginTop: 8 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 18 }}>
          <div className="brand-mark">
            <GitBranch size={17} />
          </div>
          <div>
            <h1 style={{ fontSize: "1.1rem", fontWeight: 700 }}>
              {mode === "login" ? "Sign in to your workspace" : "Create your account"}
            </h1>
            <p style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
              Adaptive LLM Routing &amp; Cost Optimization
            </p>
          </div>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            gap: 6,
            background: "var(--bg-subtle)",
            padding: 4,
            borderRadius: "var(--radius-md)",
            marginBottom: 18,
          }}
        >
          <button
            type="button"
            className="btn btn-sm"
            style={{
              background: mode === "login" ? "var(--bg-surface)" : "transparent",
              color: mode === "login" ? "var(--text-primary)" : "var(--text-muted)",
              boxShadow: mode === "login" ? "var(--shadow-xs)" : "none",
            }}
            onClick={() => switchMode("login")}
          >
            Login
          </button>
          <button
            type="button"
            className="btn btn-sm"
            style={{
              background: mode === "signup" ? "var(--bg-surface)" : "transparent",
              color: mode === "signup" ? "var(--text-primary)" : "var(--text-muted)",
              boxShadow: mode === "signup" ? "var(--shadow-xs)" : "none",
            }}
            onClick={() => switchMode("signup")}
          >
            Sign Up
          </button>
        </div>

        {error && (
          <div className="error-banner" style={{ marginBottom: 14 }}>
            {error}
          </div>
        )}

        {mode === "login" ? (
          <form onSubmit={handleLogin}>
            <div className="form-field">
              <label htmlFor="login-id">Email or Username</label>
              <input
                id="login-id"
                type="text"
                className="form-input"
                placeholder="you@example.com or username"
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                autoComplete="username"
              />
            </div>

            <div className="form-field">
              <label htmlFor="login-pwd">Password</label>
              <div className="password-wrap">
                <input
                  id="login-pwd"
                  type={showLoginPwd ? "text" : "password"}
                  className="form-input"
                  placeholder="Enter your password"
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  autoComplete="current-password"
                  style={{ paddingRight: 36 }}
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowLoginPwd((v) => !v)}
                  aria-label={showLoginPwd ? "Hide password" : "Show password"}
                >
                  {showLoginPwd ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ width: "100%", marginTop: 6 }}
            >
              {loading && <span className="spinner" />}
              <span>{loading ? "Signing in..." : "Sign In"}</span>
            </button>
          </form>
        ) : (
          <form onSubmit={handleSignup}>
            <div className="form-field">
              <label htmlFor="signup-name">Full Name</label>
              <input
                id="signup-name"
                type="text"
                className="form-input"
                placeholder="Jane Doe"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </div>

            <div className="form-field">
              <label htmlFor="signup-username">Username</label>
              <input
                id="signup-username"
                type="text"
                className="form-input"
                placeholder="janedoe"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
              />
            </div>

            <div className="form-field">
              <label htmlFor="signup-email">Email</label>
              <input
                id="signup-email"
                type="email"
                className="form-input"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
              />
            </div>

            <div className="form-field">
              <label htmlFor="signup-pwd">Password</label>
              <div className="password-wrap">
                <input
                  id="signup-pwd"
                  type={showSignupPwd ? "text" : "password"}
                  className="form-input"
                  placeholder="At least 6 characters"
                  value={signupPassword}
                  onChange={(e) => setSignupPassword(e.target.value)}
                  autoComplete="new-password"
                  style={{ paddingRight: 36 }}
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowSignupPwd((v) => !v)}
                  aria-label={showSignupPwd ? "Hide password" : "Show password"}
                >
                  {showSignupPwd ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="signup-confirm">Confirm Password</label>
              <input
                id="signup-confirm"
                type={showSignupPwd ? "text" : "password"}
                className="form-input"
                placeholder="Re-enter password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                autoComplete="new-password"
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ width: "100%", marginTop: 6 }}
            >
              {loading && <span className="spinner" />}
              <span>{loading ? "Creating account..." : "Create Account"}</span>
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
