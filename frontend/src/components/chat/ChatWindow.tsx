import React, { useEffect, useRef } from "react";
import { ConversationMessageItem } from "../../types/api";
import { MessageBubble } from "./MessageBubble";

interface ChatWindowProps {
  messages: ConversationMessageItem[];
  loadingHistory: boolean;
  sending: boolean;
  error: string | null;
}

export const ChatWindow: React.FC<ChatWindowProps> = ({
  messages,
  loadingHistory,
  sending,
  error,
}) => {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, sending]);

  return (
    <div className="chat-messages-scroll">
      {loadingHistory && (
        <div className="empty-state">
          <div className="spinner" style={{ width: 22, height: 22, marginBottom: 10 }} />
          <p>Loading conversation history...</p>
        </div>
      )}

      {!loadingHistory && messages.length === 0 && !sending && !error && (
        <div className="empty-state">
          <h3>Start a new conversation</h3>
          <p style={{ maxWidth: 460, margin: "0 auto", fontSize: "0.86rem" }}>
            Your prompt will be classified for complexity, routed to the optimal
            Ollama or Groq model, and saved with LangGraph memory optimization.
          </p>
        </div>
      )}

      {!loadingHistory &&
        messages.map((msg) => <MessageBubble key={msg.id} message={msg} />)}

      {sending && (
        <div className="message-row assistant">
          <div className="message-card">
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
              <span className="spinner" style={{ color: "var(--accent)" }} />
              <strong style={{ fontSize: "0.86rem" }}>
                Executing adaptive routing &amp; memory pipeline...
              </strong>
            </div>
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                alignItems: "center",
                gap: 8,
                fontSize: "0.78rem",
                color: "var(--text-secondary)",
              }}
            >
              <span className="badge">Retrieving Memory</span>
              <span>→</span>
              <span className="badge">Analyzing Complexity</span>
              <span>→</span>
              <span className="badge">Selecting Model</span>
              <span>→</span>
              <span className="badge">Generating Response</span>
            </div>
            <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: 8 }}>
              Model selection will appear once the backend classifier and router complete.
            </div>
          </div>
        </div>
      )}

      {error && <div className="error-banner">{error}</div>}

      <div ref={bottomRef} />
    </div>
  );
};
