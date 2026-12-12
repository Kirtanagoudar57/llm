import {
  ChatResponse,
  ConversationHistoryResponse,
  ConversationSummaryItem,
} from "../types/api";
import { apiFetch } from "./apiClient";

export const chatService = {
  async listConversations(onUnauthorized?: () => void): Promise<ConversationSummaryItem[]> {
    const data = await apiFetch<{ conversations: ConversationSummaryItem[] }>("/api/conversations", {
      method: "GET",
      onUnauthorized,
    });
    return data.conversations || [];
  },

  async createNewConversation(onUnauthorized?: () => void): Promise<{ conversation_id: string }> {
    return apiFetch<{ conversation_id: string }>("/api/conversations/new", {
      method: "POST",
      onUnauthorized,
    });
  },

  async getConversation(
    conversationId: string,
    onUnauthorized?: () => void,
    signal?: AbortSignal
  ): Promise<ConversationHistoryResponse> {
    return apiFetch<ConversationHistoryResponse>(`/api/conversations/${encodeURIComponent(conversationId)}`, {
      method: "GET",
      onUnauthorized,
      signal,
    });
  },

  async sendMessage(
    prompt: string,
    conversationId: string,
    onUnauthorized?: () => void,
    signal?: AbortSignal
  ): Promise<ChatResponse> {
    return apiFetch<ChatResponse>("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        prompt,
        conversation_id: conversationId,
      }),
      onUnauthorized,
      signal,
    });
  },
};
