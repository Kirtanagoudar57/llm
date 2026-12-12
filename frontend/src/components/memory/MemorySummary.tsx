import React, { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";

interface MemorySummaryProps {
  conversationId: string;
  summary: string | null;
  updatedAt: string | null;
  memoryStatus: string;
}

export const MemorySummary: React.FC<MemorySummaryProps> = ({
  conversationId,
  summary,
  updatedAt,
  memoryStatus,
}) => {
  const [expanded, setExpanded] = useState(true);

  const formattedTime = updatedAt
    ? new Date(updatedAt).toLocaleString()
    : "--";

  return (
    <div className="saas-card">
      <div className="saas-card-header">
        <div>
          <div className="saas-card-title">Consolidated Memory Summary (PostgreSQL)</div>
          <div className="saas-card-subtitle">
            Thread:{" "}
            <span style={{ fontFamily: "var(--font-mono)" }}>{conversationId}</span>{" "}
            &middot; Last updated: {formattedTime}
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span
            className={`badge ${
              memoryStatus === "Summarized"
                ? "badge-low"
                : memoryStatus === "Window Active"
                ? "badge-medium"
                : ""
            }`}
          >
            {memoryStatus}
          </span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setExpanded((prev) => !prev)}
          >
            {expanded ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
            <span>{expanded ? "Collapse" : "Expand"}</span>
          </button>
        </div>
      </div>

      {expanded && (
        <div
          style={{
            background: "var(--bg-canvas)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            padding: 14,
            fontFamily: summary ? "var(--font-mono)" : "var(--font-sans)",
            fontSize: "0.83rem",
            lineHeight: 1.65,
            color: summary ? "var(--text-primary)" : "var(--text-muted)",
            maxHeight: 240,
            overflowY: "auto",
            whiteSpace: "pre-wrap",
          }}
        >
          {summary ||
            "No consolidated summary has been generated for this thread yet. Summarization is triggered automatically when the message threshold is reached."}
        </div>
      )}
    </div>
  );
};
