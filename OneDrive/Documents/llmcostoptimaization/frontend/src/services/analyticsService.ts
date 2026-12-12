import { AnalyticsRange, AnalyticsResponse, HealthResponse } from "../types/api";
import { apiFetch } from "./apiClient";

export const analyticsService = {
  async getAnalytics(
    range: AnalyticsRange,
    onUnauthorized?: () => void
  ): Promise<AnalyticsResponse> {
    return apiFetch<AnalyticsResponse>(`/api/analytics?range=${encodeURIComponent(range)}`, {
      method: "GET",
      onUnauthorized,
    });
  },

  async getHealth(): Promise<HealthResponse> {
    return apiFetch<HealthResponse>("/health", {
      method: "GET",
      skipAuth: true,
    });
  },
};
