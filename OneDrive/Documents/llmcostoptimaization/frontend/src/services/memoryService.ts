import { MemoryAnalyticsResponse } from "../types/api";
import { apiFetch } from "./apiClient";

export const memoryService = {
  async listMemoryOverview(onUnauthorized?: () => void): Promise<MemoryAnalyticsResponse[]> {
    const data = await apiFetch<{ conversations: MemoryAnalyticsResponse[] }>("/api/memory", {
      method: "GET",
      onUnauthorized,
    });
    return data.conversations || [];
  },

  async getConversationMemory(
    conversationId: string,
    onUnauthorized?: () => void
  ): Promise<MemoryAnalyticsResponse> {
    return apiFetch<MemoryAnalyticsResponse>(`/api/memory/${encodeURIComponent(conversationId)}`, {
      method: "GET",
      onUnauthorized,
    });
  },
};
