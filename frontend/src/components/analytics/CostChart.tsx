import React from "react";
import { AnalyticsModelBreakdown, AnalyticsTrendPoint } from "../../types/api";

interface CostChartProps {
  trends: AnalyticsTrendPoint[];
  modelBreakdown: AnalyticsModelBreakdown[];
  adaptiveCost: number | null;
  baselineCost: number | null;
}

function fmtUsd(val: number | null): string {
  if (val === null || Number.isNaN(val)) return "--";
  return `$${val.toFixed(6)}`;
}

export const CostChart: React.FC<CostChartProps> = ({
  trends,
  modelBreakdown,
  adaptiveCost,
  baselineCost,
}) => {
  const maxTrendCost = Math.max(
    0.000001,
    ...trends.map((t) => Math.max(t.baseline_cost, t.adaptive_cost))
  );

  const hasComparison = adaptiveCost !== null && baselineCost !== null && baselineCost > 0;
  const adaptiveWidthPct = hasComparison
    ? Math.min(100, Math.max(2, (adaptiveCost / baselineCost) * 100))
    : 0;

  return (
    <div className="grid-2">
      {/* Adaptive vs Always-High Comparison + Trend */}
      <div className="saas-card">
        <div className="saas-card-header">
          <div>
            <div className="saas-card-title">Adaptive vs Always-High Baseline</div>
            <div className="saas-card-subtitle">
              Measured spend compared against routing every request to GPT-OSS 120B
            </div>
          </div>
        </div>

        {!hasComparison ? (
          <div className="empty-state" style={{ padding: "28px 12px" }}>
            <p>No cost comparison data recorded for this range.</p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", marginBottom: 6 }}>
                <span style={{ fontWeight: 500 }}>Adaptive Routing Total</span>
                <span style={{ fontFamily: "var(--font-mono)", fontWeight: 600 }}>
                  {fmtUsd(adaptiveCost)}
                </span>
              </div>
              <div className="progress-track">
                <div className="progress-fill positive" style={{ width: `${adaptiveWidthPct}%` }} />
              </div>
            </div>

            <div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", marginBottom: 6 }}>
                <span style={{ fontWeight: 500 }}>Always-High Baseline (GPT-OSS 120B)</span>
                <span style={{ fontFamily: "var(--font-mono)", fontWeight: 600 }}>
                  {fmtUsd(baselineCost)}
                </span>
              </div>
              <div className="progress-track">
                <div className="progress-fill" style={{ width: "100%", background: "#94a3b8" }} />
              </div>
            </div>

            {trends.length > 0 && (
              <div style={{ marginTop: 10, borderTop: "1px solid var(--border-subtle)", paddingTop: 14 }}>
                <div style={{ fontSize: "0.78rem", fontWeight: 600, color: "var(--text-muted)", marginBottom: 10 }}>
                  DAILY COST TREND (BASELINE VS ADAPTIVE)
                </div>
                <div style={{ display: "flex", alignItems: "flex-end", gap: 10, height: 110 }}>
                  {trends.map((t) => {
                    const baseH = Math.max(6, Math.round((t.baseline_cost / maxTrendCost) * 86));
                    const adapH = Math.max(4, Math.round((t.adaptive_cost / maxTrendCost) * 86));
                    return (
                      <div
                        key={t.date}
                        style={{
                          flex: 1,
                          display: "flex",
                          flexDirection: "column",
                          alignItems: "center",
                          gap: 6,
                        }}
                        title={`${t.date}: Adaptive ${fmtUsd(t.adaptive_cost)} vs Baseline ${fmtUsd(t.baseline_cost)}`}
                      >
                        <div style={{ display: "flex", alignItems: "flex-end", gap: 4, height: 90 }}>
                          <div
                            style={{
                              width: 12,
                              height: baseH,
                              background: "#cbd5e1",
                              borderRadius: "4px 4px 0 0",
                            }}
                          />
                          <div
                            style={{
                              width: 12,
                              height: adapH,
                              background: "var(--tier-low)",
                              borderRadius: "4px 4px 0 0",
                            }}
                          />
                        </div>
                        <span style={{ fontSize: "0.7rem", fontFamily: "var(--font-mono)", color: "var(--text-muted)" }}>
                          {t.date.slice(5)}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Model-wise API Cost Breakdown */}
      <div className="saas-card">
        <div className="saas-card-header">
          <div>
            <div className="saas-card-title">Model-Wise API Cost Breakdown</div>
            <div className="saas-card-subtitle">
              Actual cost and request count grouped by routed model
            </div>
          </div>
        </div>

        {modelBreakdown.length === 0 ? (
          <div className="empty-state" style={{ padding: "28px 12px" }}>
            <p>No routed model requests recorded yet.</p>
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Model</th>
                <th>Provider</th>
                <th>Requests</th>
                <th>Cost (USD)</th>
              </tr>
            </thead>
            <tbody>
              {modelBreakdown.map((m) => (
                <tr key={`${m.model}-${m.provider}`}>
                  <td style={{ fontFamily: "var(--font-mono)", fontSize: "0.8rem" }}>{m.model}</td>
                  <td>
                    <span className={`badge ${m.provider === "ollama" ? "badge-low" : "badge-medium"}`}>
                      {m.provider === "ollama" ? "Ollama" : "Groq"}
                    </span>
                  </td>
                  <td style={{ fontFamily: "var(--font-mono)" }}>{m.requests}</td>
                  <td style={{ fontFamily: "var(--font-mono)" }}>{fmtUsd(m.adaptive_cost)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};
