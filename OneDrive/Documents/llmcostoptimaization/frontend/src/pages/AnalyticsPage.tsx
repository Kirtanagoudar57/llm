import React, { useEffect, useState } from "react";
import { AnalyticsRange, AnalyticsResponse } from "../types/api";
import { analyticsService } from "../services/analyticsService";
import { MetricCard } from "../components/analytics/MetricCard";
import { CostChart } from "../components/analytics/CostChart";
import { PerformanceChart } from "../components/analytics/PerformanceChart";

interface AnalyticsPageProps {
  onUnauthorized: () => void;
}

const RANGE_OPTIONS: { id: AnalyticsRange; label: string }[] = [
  { id: "today", label: "Today" },
  { id: "7d", label: "Last 7 days" },
  { id: "30d", label: "Last 30 days" },
  { id: "all", label: "All time" },
];

function fmtUsd(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  return `$${val.toFixed(6)}`;
}

function fmtPct(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  return `${val.toFixed(1)}%`;
}

function fmtSec(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  return `${val.toFixed(3)} s`;
}

function fmtNum(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  return val.toLocaleString();
}

export const AnalyticsPage: React.FC<AnalyticsPageProps> = ({ onUnauthorized }) => {
  const [range, setRange] = useState<AnalyticsRange>("all");
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await analyticsService.getAnalytics(range, onUnauthorized);
        if (active) setData(res);
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load analytics.");
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [range, onUnauthorized]);

  const cost = data?.cost_summary;
  const perf = data?.performance_summary;
  const hasSavings = cost?.savings_amount !== null && cost?.savings_amount !== undefined && cost.savings_amount > 0;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
      {/* Range Filter Bar */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700 }}>
            Cost Optimization &amp; Performance Analytics
          </h2>
          <p style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
            Scoped strictly to your authenticated requests in PostgreSQL ({data ? data.total_requests : "--"} requests processed)
          </p>
        </div>

        <div
          style={{
            display: "inline-flex",
            background: "var(--bg-surface)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            padding: 3,
            gap: 2,
          }}
          role="group"
          aria-label="Date range filter"
        >
          {RANGE_OPTIONS.map((opt) => (
            <button
              key={opt.id}
              type="button"
              className="btn btn-sm"
              style={{
                background: range === opt.id ? "var(--accent-soft)" : "transparent",
                color: range === opt.id ? "var(--accent)" : "var(--text-secondary)",
                fontWeight: range === opt.id ? 600 : 500,
              }}
              onClick={() => setRange(opt.id)}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {loading ? (
        <div className="saas-card empty-state">
          <div className="spinner" style={{ width: 22, height: 22, marginBottom: 10 }} />
          <p>Loading cost and performance metrics...</p>
        </div>
      ) : !data || data.total_requests === 0 ? (
        <div className="saas-card empty-state">
          <h3>No analytics data recorded for this period</h3>
          <p style={{ maxWidth: 460, margin: "0 auto", fontSize: "0.86rem" }}>
            Submit prompts in the Chat workspace to record real routing cost,
            latency, and token telemetry.
          </p>
        </div>
      ) : (
        <>
          {/* Section A: Cost Optimization Impact */}
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div style={{ fontSize: "0.82rem", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-muted)" }}>
              A. Cost Optimization Impact
            </div>

            <div className="kpi-grid">
              <MetricCard
                label="Adaptive Routing Cost"
                value={fmtUsd(cost?.adaptive_cost)}
                subtitle="Includes classifier + routed model + summarizer"
              />
              <MetricCard
                label="Always-High Baseline Cost"
                value={fmtUsd(cost?.baseline_cost)}
                subtitle="Hypothetical GPT-OSS 120B cost"
              />
              <MetricCard
                label="Absolute Dollar Savings"
                value={fmtUsd(cost?.savings_amount)}
                subtitle={hasSavings ? "Saved vs Always-High baseline" : "No net cost savings recorded"}
                positive={Boolean(hasSavings)}
              />
              <MetricCard
                label="Cost Reduction Percentage"
                value={fmtPct(cost?.savings_percentage)}
                subtitle={`${data.total_requests} requests processed`}
                positive={Boolean(cost?.savings_percentage && cost.savings_percentage > 0)}
              />
            </div>

            <CostChart
              trends={data.trends}
              modelBreakdown={data.model_breakdown}
              adaptiveCost={cost?.adaptive_cost ?? null}
              baselineCost={cost?.baseline_cost ?? null}
            />
          </div>

          {/* Section B: Performance & Token Telemetry */}
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div style={{ fontSize: "0.82rem", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", color: "var(--text-muted)" }}>
              B. Performance &amp; Token Telemetry
            </div>

            <div className="kpi-grid-3">
              <MetricCard
                label="Avg Classifier Latency"
                value={fmtSec(perf?.avg_classification_latency)}
                subtitle="Groq complexity evaluation"
              />
              <MetricCard
                label="Avg Generation Latency"
                value={fmtSec(perf?.avg_generation_latency)}
                subtitle="Selected LLM response time"
              />
              <MetricCard
                label="Avg Total Latency"
                value={fmtSec(perf?.avg_total_latency)}
                subtitle="End-to-end request duration"
              />
              <MetricCard
                label="Prompt Tokens"
                value={fmtNum(perf?.total_input_tokens)}
                subtitle="Total input tokens sent"
              />
              <MetricCard
                label="Completion Tokens"
                value={fmtNum(perf?.total_output_tokens)}
                subtitle="Total output tokens generated"
              />
              <MetricCard
                label="Total Tokens"
                value={fmtNum(perf?.total_tokens)}
                subtitle="Combined generation tokens"
              />
            </div>

            <PerformanceChart
              trends={data.trends}
              modelBreakdown={data.model_breakdown}
              complexityDistribution={data.complexity_distribution}
            />

            {/* Recent Request Log */}
            <div className="saas-card">
              <div className="saas-card-header">
                <div>
                  <div className="saas-card-title">Recent Routed Requests</div>
                  <div className="saas-card-subtitle">Latest 25 executions in PostgreSQL</div>
                </div>
              </div>
              <div style={{ overflowX: "auto" }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Complexity</th>
                      <th>Model</th>
                      <th>Provider</th>
                      <th>Total Latency</th>
                      <th>Tokens</th>
                      <th>Adaptive Cost</th>
                      <th>Savings</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_requests.map((r) => (
                      <tr key={r.id}>
                        <td>
                          <span
                            className={`badge ${
                              r.complexity === "LOW"
                                ? "badge-low"
                                : r.complexity === "MEDIUM"
                                ? "badge-medium"
                                : "badge-high"
                            }`}
                          >
                            {r.complexity}
                          </span>
                        </td>
                        <td style={{ fontFamily: "var(--font-mono)", fontSize: "0.8rem" }}>
                          {r.actual_model_used}
                        </td>
                        <td>{r.provider === "ollama" ? "Ollama" : "Groq"}</td>
                        <td style={{ fontFamily: "var(--font-mono)" }}>{r.total_latency.toFixed(3)} s</td>
                        <td style={{ fontFamily: "var(--font-mono)" }}>
                          {r.total_tokens !== null ? r.total_tokens.toLocaleString() : "--"}
                        </td>
                        <td style={{ fontFamily: "var(--font-mono)" }}>${r.adaptive_cost.toFixed(6)}</td>
                        <td style={{ fontFamily: "var(--font-mono)", color: r.savings_amount > 0 ? "var(--tier-low)" : "var(--text-secondary)" }}>
                          ${r.savings_amount.toFixed(6)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
