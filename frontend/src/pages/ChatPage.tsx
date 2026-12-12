import React, { useEffect, useRef, useState } from "react";
import { Plus, MessageSquare } from "lucide-react";
import {
  ConversationMessageItem,
  ConversationSummaryItem,
} from "../types/api";
import { chatService } from "../services/chatService";
import {
  ApiError,
  getStoredConversationId,
  setStoredConversationId,
} from "../services/apiClient";
import { ChatWindow } from "../components/chat/ChatWindow";
import { PromptInput } from "../components/chat/PromptInput";

interface ChatPageProps {
  onUnauthorized: () => void;
  onConversationChanged?: (convId: string) => void;
}

export const ChatPage: React.FC<ChatPageProps> = ({
  onUnauthorized,
  onConversationChanged,
}) => {
  const [conversations, setConversations] = useState<ConversationSummaryItem[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ConversationMessageItem[]>([]);
  const [promptInput, setPromptInput] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Concurrency guards so late async responses from an old thread never overwrite a new chat
  const sessionNonceRef = useRef(0);
  const activeConvRef = useRef<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const cancelPending = () => {
    sessionNonceRef.current += 1;
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
  };

  const refreshConversationList = async () => {
    const nonce = sessionNonceRef.current;
    try {
      const list = await chatService.listConversations(onUnauthorized);
      if (nonce !== sessionNonceRef.current) return;
      setConversations(list);
    } catch {
      // handled via auth callback if 401
    }
  };

  const selectAndLoadConversation = async (convId: string) => {
    cancelPending();
    const nonce = sessionNonceRef.current;
    activeConvRef.current = convId;
    setActiveConvId(convId);
    setStoredConversationId(convId);
    onConversationChanged?.(convId);

    setMessages([]);
    setError(null);
    setLoadingHistory(true);

    const controller = new AbortController();
    abortControllerRef.current = controller;

    try {
      const data = await chatService.getConversation(convId, onUnauthorized, controller.signal);
      if (nonce !== sessionNonceRef.current || activeConvRef.current !== convId) return;
      setMessages(data.messages || []);
    } catch (err) {
      if ((err as Error)?.name === "AbortError") return;
      if (nonce !== sessionNonceRef.current) return;

      if (err instanceof ApiError && (err.status === 403 || err.status === 404)) {
        // Stale or foreign conversation ID -> automatically provision a fresh user-owned chat
        setStoredConversationId(null);
        await handleCreateNewChat();
        return;
      }
      setError(err instanceof Error ? err.message : "Failed to load conversation.");
    } finally {
      if (nonce === sessionNonceRef.current) {
        setLoadingHistory(false);
      }
    }
  };

  const handleCreateNewChat = async () => {
    cancelPending();
    const nonce = sessionNonceRef.current;

    setMessages([]);
    setPromptInput("");
    setError(null);
    setSending(false);
    setLoadingHistory(false);

    try {
      const created = await chatService.createNewConversation(onUnauthorized);
      if (nonce !== sessionNonceRef.current) return;
      const newId = created.conversation_id;
      activeConvRef.current = newId;
      setActiveConvId(newId);
      setStoredConversationId(newId);
      onConversationChanged?.(newId);
      await refreshConversationList();
    } catch (err) {
      if (nonce !== sessionNonceRef.current) return;
      setError(err instanceof Error ? err.message : "Failed to create new chat.");
    }
  };

  // Initialize on mount: restore stored conversation only if it belongs to this user; otherwise start a fresh empty chat
  useEffect(() => {
    let mounted = true;
    const init = async () => {
      await refreshConversationList();
      if (!mounted) return;
      const storedId = getStoredConversationId();
      if (storedId) {
        await selectAndLoadConversation(storedId);
      } else {
        await handleCreateNewChat();
      }
    };
    init();

    return () => {
      mounted = false;
      cancelPending();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSendPrompt = async () => {
    const cleanPrompt = promptInput.trim();
    if (!cleanPrompt || sending) return;

    let targetConvId = activeConvRef.current;
    if (!targetConvId) {
      const created = await chatService.createNewConversation(onUnauthorized);
      targetConvId = created.conversation_id;
      activeConvRef.current = targetConvId;
      setActiveConvId(targetConvId);
      setStoredConversationId(targetConvId);
      onConversationChanged?.(targetConvId);
    }

    const requestNonce = sessionNonceRef.current;
    const controller = new AbortController();
    abortControllerRef.current = controller;

    // Optimistic local user message for immediate feedback
    const tempUserMsg: ConversationMessageItem = {
      id: Date.now(),
      role: "user",
      content: cleanPrompt,
      token_count: 0,
    };
    setMessages((prev) => [...prev, tempUserMsg]);
    setSending(true);
    setError(null);

    try {
      const res = await chatService.sendMessage(
        cleanPrompt,
        targetConvId,
        onUnauthorized,
        controller.signal
      );

      if (
        requestNonce !== sessionNonceRef.current ||
        activeConvRef.current !== targetConvId
      ) {
        return;
      }

      // Clear input only after successful submission
      setPromptInput("");

      const assistantMsg: ConversationMessageItem = {
        id: Date.now() + 1,
        role: "assistant",
        content: res.result.response,
        token_count: res.metrics.output_tokens ?? 0,
        metadata: {
          prompt: res.prompt,
          classification: res.classification,
          routing: res.routing,
          metrics: res.metrics,
        },
      };

      setMessages((prev) => [...prev, assistantMsg]);
      await refreshConversationList();
    } catch (err) {
      if ((err as Error)?.name === "AbortError") return;
      if (
        requestNonce !== sessionNonceRef.current ||
        activeConvRef.current !== targetConvId
      ) {
        return;
      }

      // Remove optimistic user message if request never succeeded
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id));

      if (err instanceof ApiError && err.status === 403) {
        setError(
          `${err.message} Starting a fresh conversation belonging to your account.`
        );
        setStoredConversationId(null);
        await handleCreateNewChat();
        return;
      }

      setError(err instanceof Error ? err.message : "Failed to generate response.");
    } finally {
      if (requestNonce === sessionNonceRef.current) {
        setSending(false);
      }
    }
  };

  return (
    <div className="chat-workspace">
      {/* Left Conversation History Sidebar */}
      <div className="thread-panel">
        <div className="thread-panel-header">
          <button
            type="button"
            className="btn btn-primary"
            style={{ width: "100%" }}
            onClick={handleCreateNewChat}
          >
            <Plus size={16} />
            <span>New Chat</span>
          </button>
        </div>

        <div className="thread-list" aria-label="Conversation history">
          {conversations.length === 0 ? (
            <div style={{ padding: 16, fontSize: "0.8rem", color: "var(--text-muted)", textAlign: "center" }}>
              No previous conversations yet.
            </div>
          ) : (
            conversations.map((c) => (
              <button
                key={c.conversation_id}
                type="button"
                className={`thread-item ${activeConvId === c.conversation_id ? "active" : ""}`}
                onClick={() => {
                  if (c.conversation_id !== activeConvId) {
                    selectAndLoadConversation(c.conversation_id);
                  }
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <MessageSquare size={13} color="var(--text-muted)" style={{ flexShrink: 0 }} />
                  <span className="thread-title">{c.title || "New Chat"}</span>
                </div>
                <span className="thread-meta">
                  {c.conversation_id.slice(0, 12)} &middot; {c.message_count} msgs
                </span>
              </button>
            ))
          )}
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="chat-main-panel">
        <div className="chat-main-header">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span style={{ fontWeight: 600, fontSize: "0.9rem" }}>Active Thread</span>
            <span className="badge badge-mono">
              {activeConvId ? activeConvId : "Initializing..."}
            </span>
          </div>
          <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
            Model selection is shown per assistant response
          </span>
        </div>

        <ChatWindow
          messages={messages}
          loadingHistory={loadingHistory}
          sending={sending}
          error={error}
        />

        <PromptInput
          value={promptInput}
          onChange={setPromptInput}
          onSubmit={handleSendPrompt}
          disabled={sending || loadingHistory}
        />
      </div>
    </div>
  );
};
