import React, { useEffect, useState } from "react";
import { MemoryAnalyticsResponse } from "../types/api";
import { memoryService } from "../services/memoryService";
import { getStoredConversationId } from "../services/apiClient";
import { MemoryMetricCard } from "../components/memory/MemoryMetricCard";
import { ContextComparison } from "../components/memory/ContextComparison";
import { MemorySummary } from "../components/memory/MemorySummary";

interface MemoryPageProps {
  onUnauthorized: () => void;
  selectedConversationId?: string | null;
}

function fmtTokens(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  return val.toLocaleString();
}

function fmtUsd(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  return `$${val.toFixed(6)}`;
}

export const MemoryPage: React.FC<MemoryPageProps> = ({
  onUnauthorized,
  selectedConversationId,
}) => {
  const [conversations, setConversations] = useState<MemoryAnalyticsResponse[]>([]);
  const [activeId, setActiveId] = useState<string>("");
  const [detail, setDetail] = useState<MemoryAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const loadOverview = async () => {
      setLoading(true);
      setError(null);
      try {
        const list = await memoryService.listMemoryOverview(onUnauthorized);
        if (!active) return;
        setConversations(list);

        const preferred =
          selectedConversationId || getStoredConversationId() || list[0]?.conversation_id || "";
        const match = list.find((c) => c.conversation_id === preferred) || list[0] || null;
        if (match) {
          setActiveId(match.conversation_id);
          setDetail(match);
        } else {
          setActiveId("");
          setDetail(null);
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load memory metrics.");
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    loadOverview();
    return () => {
      active = false;
    };
  }, [onUnauthorized, selectedConversationId]);

  const handleSelectThread = async (convId: string) => {
    setActiveId(convId);
    setError(null);
    try {
      const res = await memoryService.getConversationMemory(convId, onUnauthorized);
      setDetail(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load thread memory.");
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* Header + Thread Selector */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700 }}>
            Conversation Memory Optimization
          </h2>
          <p style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
            Intelligent conversation summarization and context compression
          </p>
        </div>

        {conversations.length > 0 && (
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <label htmlFor="memory-thread-select" style={{ fontSize: "0.8rem", color: "var(--text-secondary)", fontWeight: 500 }}>
              Conversation:
            </label>
            <select
              id="memory-thread-select"
              className="form-input"
              style={{ width: "auto", minWidth: 240, padding: "6px 10px", fontFamily: "var(--font-mono)", fontSize: "0.8rem" }}
              value={activeId}
              onChange={(e) => handleSelectThread(e.target.value)}
            >
              {conversations.map((c) => (
                <option key={c.conversation_id} value={c.conversation_id}>
                  {c.conversation_id} ({c.total_messages} msgs · {c.memory_status})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {error && <div className="error-banner">{error}</div>}

      {loading ? (
        <div className="saas-card empty-state">
          <div className="spinner" style={{ width: 22, height: 22, marginBottom: 10 }} />
          <p>Loading memory optimization telemetry...</p>
        </div>
      ) : !detail ? (
        <div className="saas-card empty-state">
          <h3>No conversations available yet</h3>
          <p style={{ maxWidth: 460, margin: "0 auto", fontSize: "0.86rem" }}>
            Start a conversation in the Chat workspace to inspect history
            compression, token savings, and PostgreSQL summaries.
          </p>
        </div>
      ) : (
        <>
          {/* Three Primary Metrics */}
          <div className="kpi-grid-3">
            <MemoryMetricCard
              label="Full History Tokens"
              value={fmtTokens(detail.full_history_tokens)}
              subtitle="Complete history before compression"
            />
            <MemoryMetricCard
              label="Compressed Context"
              value={fmtTokens(detail.compressed_context_tokens)}
              subtitle="Consolidated summary + recent window"
            />
            <MemoryMetricCard
              label="Context Reduction"
              value={
                detail.context_reduction_percentage !== null
                  ? `${detail.context_reduction_percentage.toFixed(1)}%`
                  : "--"
              }
              subtitle={
                detail.tokens_saved !== null
                  ? `${detail.tokens_saved.toLocaleString()} tokens saved`
                  : "Awaiting conversation messages"
              }
              positive={
                detail.context_reduction_percentage !== null &&
                detail.context_reduction_percentage > 0
              }
            />
          </div>

          {/* Visual Comparison */}
          <ContextComparison
            fullHistoryTokens={detail.full_history_tokens}
            compressedTokens={detail.compressed_context_tokens}
            tokensSaved={detail.tokens_saved}
            reductionPercentage={detail.context_reduction_percentage}
            windowSize={detail.window_size}
          />

          {/* Additional Memory Analytics */}
          <div className="saas-card">
            <div className="saas-card-header">
              <div>
                <div className="saas-card-title">Summarization Telemetry</div>
                <div className="saas-card-subtitle">
                  Threshold triggers at {detail.threshold_messages} messages; preserves {detail.window_size} recent messages verbatim
                </div>
              </div>
              <span className="badge badge-mono">{detail.summarizer_model}</span>
            </div>

            <div className="kpi-grid">
              <div style={{ padding: "8px 0" }}>
                <div className="kpi-label">Total Messages Stored</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.1rem" }}>
                  {detail.total_messages}
                </div>
              </div>
              <div style={{ padding: "8px 0" }}>
                <div className="kpi-label">Messages Summarized</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.1rem" }}>
                  {detail.messages_summarized}
                </div>
              </div>
              <div style={{ padding: "8px 0" }}>
                <div className="kpi-label">Summarization Latency</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.1rem" }}>
                  {detail.summarization_latency !== null ? `${detail.summarization_latency.toFixed(3)} s` : "--"}
                </div>
              </div>
              <div style={{ padding: "8px 0" }}>
                <div className="kpi-label">Summarization API Cost</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.1rem" }}>
                  {fmtUsd(detail.summarization_cost)}
                </div>
              </div>
              <div style={{ padding: "8px 0" }}>
                <div className="kpi-label">Summarizer Input Tokens</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.1rem" }}>
                  {fmtTokens(detail.summarizer_input_tokens)}
                </div>
              </div>
              <div style={{ padding: "8px 0" }}>
                <div className="kpi-label">Summarizer Output Tokens</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "1.1rem" }}>
                  {fmtTokens(detail.summarizer_output_tokens)}
                </div>
              </div>
              <div style={{ padding: "8px 0" }}>
                <div className="kpi-label">Memory Status</div>
                <div style={{ fontWeight: 600, fontSize: "0.95rem" }}>{detail.memory_status}</div>
              </div>
              <div style={{ padding: "8px 0" }}>
                <div className="kpi-label">Last Summarized</div>
                <div style={{ fontSize: "0.84rem", color: "var(--text-secondary)" }}>
                  {detail.summary_updated_at
                    ? new Date(detail.summary_updated_at).toLocaleString()
                    : "--"}
                </div>
              </div>
            </div>
          </div>

          {/* Consolidated Summary Card */}
          <MemorySummary
            conversationId={detail.conversation_id}
            summary={detail.summary}
            updatedAt={detail.summary_updated_at}
            memoryStatus={detail.memory_status}
          />
        </>
      )}
    </div>
  );
};
