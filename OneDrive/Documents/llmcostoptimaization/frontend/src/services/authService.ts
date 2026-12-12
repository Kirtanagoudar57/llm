import { TokenResponse, UserProfile } from "../types/api";
import { apiFetch, clearStoredSession, setAuthToken } from "./apiClient";

export const authService = {
  async login(emailOrUsername: string, password: string): Promise<TokenResponse> {
    const data = await apiFetch<TokenResponse>("/auth/login", {
      method: "POST",
      skipAuth: true,
      body: JSON.stringify({
        email_or_username: emailOrUsername,
        password,
      }),
    });
    setAuthToken(data.access_token);
    localStorage.setItem("current_user", JSON.stringify(data.user));
    return data;
  },

  async register(
    fullName: string,
    username: string,
    email: string,
    password: string
  ): Promise<UserProfile> {
    return apiFetch<UserProfile>("/auth/register", {
      method: "POST",
      skipAuth: true,
      body: JSON.stringify({
        full_name: fullName,
        username,
        email,
        password,
      }),
    });
  },

  async getMe(onUnauthorized?: () => void): Promise<UserProfile> {
    const user = await apiFetch<UserProfile>("/auth/me", {
      method: "GET",
      onUnauthorized,
    });
    localStorage.setItem("current_user", JSON.stringify(user));
    return user;
  },

  logout(): void {
    clearStoredSession();
  },
};
