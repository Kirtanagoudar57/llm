import React, { useState } from "react";
import { Copy, Check } from "lucide-react";
import { ConversationMessageItem } from "../../types/api";
import { ModelInfo } from "./ModelInfo";

interface MessageBubbleProps {
  message: ConversationMessageItem;
}

function escapeHtml(text: string): string {
  const div = document.createElement("div");
  div.innerText = text;
  return div.innerHTML;
}

function formatMessageHtml(text: string): string {
  const codeBlockRegex = /```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g;
  let formatted = escapeHtml(text).replace(codeBlockRegex, (_m, _lang, code) => {
    return `<pre><code>${code.trim()}</code></pre>`;
  });
  formatted = formatted.replace(/`([^`]+)`/g, "<code>$1</code>");
  formatted = formatted.replace(/\n\n/g, "</p><p>").replace(/\n/g, "<br>");
  return `<p>${formatted}</p>`;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const [copied, setCopied] = useState(false);

  if (message.role === "user") {
    return (
      <div className="message-row user">
        <div className="message-bubble">{message.content}</div>
      </div>
    );
  }

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore clipboard restrictions
    }
  };

  const routing = message.metadata?.routing;
  const classification = message.metadata?.classification;

  return (
    <div className="message-row assistant">
      <div className="message-card">
        <div className="assistant-card-top">
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <span style={{ fontWeight: 600, fontSize: "0.84rem" }}>Response generated</span>
            {routing?.actual_model_used && (
              <span className="badge badge-mono">{routing.actual_model_used}</span>
            )}
          </div>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={handleCopy}
            title="Copy response"
          >
            {copied ? <Check size={14} color="var(--tier-low)" /> : <Copy size={14} />}
            <span>{copied ? "Copied" : "Copy"}</span>
          </button>
        </div>

        <div
          className="assistant-body"
          dangerouslySetInnerHTML={{ __html: formatMessageHtml(message.content) }}
        />

        <ModelInfo
          classification={classification}
          routing={routing}
          statusLabel="Completed"
        />
      </div>
    </div>
  );
};
