import React from "react";
import { ArrowRight } from "lucide-react";

interface ContextComparisonProps {
  fullHistoryTokens: number | null;
  compressedTokens: number | null;
  tokensSaved: number | null;
  reductionPercentage: number | null;
  windowSize: number;
}

export const ContextComparison: React.FC<ContextComparisonProps> = ({
  fullHistoryTokens,
  compressedTokens,
  tokensSaved,
  reductionPercentage,
  windowSize,
}) => {
  const hasNumbers =
    fullHistoryTokens !== null &&
    compressedTokens !== null &&
    fullHistoryTokens > 0;

  const compressedWidthPct = hasNumbers
    ? Math.min(100, Math.max(4, (compressedTokens! / fullHistoryTokens!) * 100))
    : 0;

  return (
    <div className="saas-card">
      <div className="saas-card-header">
        <div>
          <div className="saas-card-title">Memory Comparison Visualization</div>
          <div className="saas-card-subtitle">
            Before-and-after token footprint across LangGraph memory optimization
          </div>
        </div>
        <span className="badge badge-mono">Recent Window: {windowSize} msgs</span>
      </div>

      {/* Pipeline Flow */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: 8,
          padding: "12px 14px",
          background: "var(--bg-canvas)",
          border: "1px solid var(--border-subtle)",
          borderRadius: "var(--radius-md)",
          marginBottom: 18,
          fontSize: "0.82rem",
        }}
      >
        <span className="badge">Full Conversation History</span>
        <ArrowRight size={14} color="var(--text-muted)" />
        <span className="badge badge-medium">LangGraph Memory Workflow</span>
        <ArrowRight size={14} color="var(--text-muted)" />
        <span className="badge">Summary + Recent Messages</span>
        <ArrowRight size={14} color="var(--text-muted)" />
        <span className="badge badge-low">Compressed LLM Context</span>
      </div>

      {!hasNumbers ? (
        <div className="empty-state" style={{ padding: "20px 12px" }}>
          <p>
            No token comparison data yet. Send messages in a conversation to
            measure full history vs compressed context tokens.
          </p>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem", marginBottom: 6 }}>
              <span>Before Compression (Full Conversation History)</span>
              <strong style={{ fontFamily: "var(--font-mono)" }}>
                {fullHistoryTokens!.toLocaleString()} tokens
              </strong>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: "100%", background: "#94a3b8" }} />
            </div>
          </div>

          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem", marginBottom: 6 }}>
              <span>After Compression (Summary + Recent Window)</span>
              <strong style={{ fontFamily: "var(--font-mono)" }}>
                {compressedTokens!.toLocaleString()} tokens
              </strong>
            </div>
            <div className="progress-track">
              <div className="progress-fill positive" style={{ width: `${compressedWidthPct}%` }} />
            </div>
          </div>

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              paddingTop: 10,
              borderTop: "1px solid var(--border-subtle)",
              fontSize: "0.84rem",
            }}
          >
            <span style={{ color: "var(--text-secondary)" }}>
              Tokens Saved:{" "}
              <strong style={{ fontFamily: "var(--font-mono)", color: "var(--text-primary)" }}>
                {tokensSaved !== null ? tokensSaved.toLocaleString() : "--"}
              </strong>
            </span>
            <span style={{ color: "var(--tier-low)", fontWeight: 600, fontFamily: "var(--font-mono)" }}>
              {reductionPercentage !== null ? `${reductionPercentage.toFixed(1)}% reduced` : "--"}
            </span>
          </div>
        </div>
      )}
    </div>
  );
};
