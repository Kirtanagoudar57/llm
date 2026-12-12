import React from "react";

interface MetricCardProps {
  label: string;
  value: string;
  subtitle?: string;
  positive?: boolean;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  subtitle,
  positive = false,
}) => {
  return (
    <div className="kpi-card">
      <div className="kpi-label">{label}</div>
      <div className={`kpi-value ${positive ? "positive" : ""}`}>{value}</div>
      {subtitle && <div className="kpi-sub">{subtitle}</div>}
    </div>
  );
};
