import React from "react";
import {
  AnalyticsComplexityDistribution,
  AnalyticsModelBreakdown,
  AnalyticsTrendPoint,
} from "../../types/api";

interface PerformanceChartProps {
  trends: AnalyticsTrendPoint[];
  modelBreakdown: AnalyticsModelBreakdown[];
  complexityDistribution: AnalyticsComplexityDistribution[];
}

export const PerformanceChart: React.FC<PerformanceChartProps> = ({
  trends,
  modelBreakdown,
  complexityDistribution,
}) => {
  const maxLatency = Math.max(0.01, ...modelBreakdown.map((m) => m.avg_generation_latency || 0));
  const maxTokens = Math.max(1, ...trends.map((t) => t.total_tokens || 0));

  return (
    <div className="grid-2">
      {/* Latency by Model & Tier Distribution */}
      <div className="saas-card">
        <div className="saas-card-header">
          <div>
            <div className="saas-card-title">Average Latency by Model</div>
            <div className="saas-card-subtitle">Measured generation latency (seconds)</div>
          </div>
        </div>

        {modelBreakdown.length === 0 ? (
          <div className="empty-state" style={{ padding: "24px 12px" }}>
            <p>No latency telemetry available yet.</p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {modelBreakdown.map((m) => {
              const pct = Math.min(100, Math.max(4, (m.avg_generation_latency / maxLatency) * 100));
              return (
                <div key={`${m.model}-${m.provider}-lat`}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", marginBottom: 4 }}>
                    <span style={{ fontFamily: "var(--font-mono)" }}>{m.model}</span>
                    <span style={{ fontFamily: "var(--font-mono)", fontWeight: 600 }}>
                      {m.avg_generation_latency.toFixed(3)} s
                    </span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        )}

        <div style={{ marginTop: 20, paddingTop: 14, borderTop: "1px solid var(--border-subtle)" }}>
          <div style={{ fontSize: "0.78rem", fontWeight: 600, color: "var(--text-muted)", marginBottom: 10 }}>
            REQUESTS BY COMPLEXITY TIER
          </div>
          {complexityDistribution.length === 0 ? (
            <div style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>No complexity data yet.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {complexityDistribution.map((item) => {
                const badgeCls =
                  item.tier === "LOW"
                    ? "badge-low"
                    : item.tier === "MEDIUM"
                    ? "badge-medium"
                    : "badge-high";
                return (
                  <div key={item.tier} style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <span className={`badge ${badgeCls}`} style={{ minWidth: 74, justifyContent: "center" }}>
                      {item.tier}
                    </span>
                    <div className="progress-track" style={{ flex: 1 }}>
                      <div
                        className="progress-fill"
                        style={{
                          width: `${item.percentage}%`,
                          background:
                            item.tier === "LOW"
                              ? "var(--tier-low)"
                              : item.tier === "MEDIUM"
                              ? "var(--tier-med)"
                              : "var(--tier-high)",
                        }}
                      />
                    </div>
                    <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.8rem", minWidth: 78, textAlign: "right" }}>
                      {item.count} ({item.percentage}%)
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Token Usage Over Time */}
      <div className="saas-card">
        <div className="saas-card-header">
          <div>
            <div className="saas-card-title">Token Usage Over Time</div>
            <div className="saas-card-subtitle">Prompt + completion tokens aggregated daily</div>
          </div>
        </div>

        {trends.length === 0 ? (
          <div className="empty-state" style={{ padding: "24px 12px" }}>
            <p>No token usage recorded for this range.</p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {trends.map((t) => {
              const pct = Math.min(100, Math.max(4, (t.total_tokens / maxTokens) * 100));
              return (
                <div key={`${t.date}-tok`}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", marginBottom: 4 }}>
                    <span style={{ fontFamily: "var(--font-mono)" }}>{t.date}</span>
                    <span style={{ fontFamily: "var(--font-mono)", color: "var(--text-secondary)" }}>
                      {t.total_tokens.toLocaleString()} tokens ({t.requests} reqs, {t.avg_latency.toFixed(2)}s avg)
                    </span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${pct}%`, background: "var(--tier-med)" }} />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
