import React from "react";
import { ClassificationResult, RoutingInfo } from "../../types/api";

interface ModelInfoProps {
  classification?: ClassificationResult;
  routing?: RoutingInfo;
  statusLabel?: string;
}

function formatProviderLabel(provider?: string): string {
  if (!provider) return "--";
  if (provider.toLowerCase() === "ollama") return "Ollama";
  if (provider.toLowerCase() === "groq") return "Groq";
  return provider;
}

function formatTierLabel(tier?: string, provider?: string): string {
  if (!tier) return "--";
  const upper = tier.toUpperCase();
  if (upper === "LOW" && provider?.toLowerCase() === "ollama") return "Local (LOW)";
  if (upper === "LOW") return "Low";
  if (upper === "MEDIUM") return "Medium";
  if (upper === "HIGH") return "High";
  return upper;
}

export const ModelInfo: React.FC<ModelInfoProps> = ({
  classification,
  routing,
  statusLabel = "Completed",
}) => {
  if (!classification && !routing) {
    return (
      <div className="model-info-strip">
        <span className="model-info-item">
          Status: <strong>{statusLabel}</strong> (model metadata unavailable for this historical message)
        </span>
      </div>
    );
  }

  const complexity = classification?.complexity ?? "--";
  const badgeClass =
    complexity === "LOW"
      ? "badge-low"
      : complexity === "MEDIUM"
      ? "badge-medium"
      : complexity === "HIGH"
      ? "badge-high"
      : "";

  const modelName = routing?.actual_model_used || classification?.recommended_model || "--";
  const providerLabel = formatProviderLabel(routing?.provider);
  const tierLabel = formatTierLabel(classification?.recommended_tier, routing?.provider);
  const confidence =
    typeof classification?.confidence === "number"
      ? `${Math.round(classification.confidence * 100)}%`
      : null;

  return (
    <div className="model-info-strip" aria-label="Model routing details">
      <span className={`badge ${badgeClass}`}>Complexity: {complexity}</span>
      <span className="model-info-item">
        Selected Model: <strong style={{ fontFamily: "var(--font-mono)" }}>{modelName}</strong>
      </span>
      <span className="model-info-item">
        Provider: <strong>{providerLabel}</strong>
      </span>
      <span className="model-info-item">
        Tier: <strong>{tierLabel}</strong>
      </span>
      {confidence && (
        <span className="model-info-item">
          Confidence: <strong>{confidence}</strong>
        </span>
      )}
      <span className="model-info-item">
        Status: <strong>{statusLabel}</strong>
      </span>
      {routing?.fallback_occurred && (
        <span className="badge badge-warning" title={routing.fallback_reason || "Fallback routing used"}>
          Fallback Used
        </span>
      )}
    </div>
  );
};
