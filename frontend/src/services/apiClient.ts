const ACCESS_TOKEN_KEY = "access_token";
const CURRENT_USER_KEY = "current_user";
const CURRENT_CONV_KEY = "current_conversation_id";

export function getApiBase(): string {
  if (typeof window === "undefined") return "http://127.0.0.1:8000";
  const { protocol, port, origin } = window.location;
  if (protocol.startsWith("http") && (port === "8000" || port === "3000" || port === "")) {
    return port === "3000" ? "" : origin.replace(/\/+$/, "");
  }
  return "http://127.0.0.1:8000";
}

export function getAuthToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function setAuthToken(token: string | null): void {
  if (token) {
    localStorage.setItem(ACCESS_TOKEN_KEY, token);
  } else {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
  }
}

export function clearStoredSession(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(CURRENT_USER_KEY);
  localStorage.removeItem(CURRENT_CONV_KEY);
  localStorage.removeItem("cached_memory_summary");
}

export function getStoredConversationId(): string | null {
  return localStorage.getItem(CURRENT_CONV_KEY);
}

export function setStoredConversationId(convId: string | null): void {
  if (convId) {
    localStorage.setItem(CURRENT_CONV_KEY, convId);
  } else {
    localStorage.removeItem(CURRENT_CONV_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit & { skipAuth?: boolean; onUnauthorized?: () => void } = {}
): Promise<T> {
  const { skipAuth, onUnauthorized, headers: customHeaders, ...rest } = options;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(customHeaders as Record<string, string> | undefined),
  };

  if (!skipAuth) {
    const token = getAuthToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  }

  const base = getApiBase();
  const res = await fetch(`${base}${path}`, {
    ...rest,
    headers,
  });

  if (res.status === 401) {
    if (onUnauthorized) onUnauthorized();
    let msg = "Authentication required or session expired.";
    try {
      const errData = await res.json();
      if (errData?.detail) msg = String(errData.detail);
    } catch {
      // ignore
    }
    throw new ApiError(msg, 401);
  }

  if (!res.ok) {
    let msg = `Request failed (HTTP ${res.status})`;
    try {
      const errData = await res.json();
      if (errData?.detail) {
        msg = typeof errData.detail === "string" ? errData.detail : JSON.stringify(errData.detail);
      }
    } catch {
      const txt = await res.text().catch(() => "");
      if (txt) msg = txt;
    }
    throw new ApiError(msg, res.status);
  }

  return res.json() as Promise<T>;
}
