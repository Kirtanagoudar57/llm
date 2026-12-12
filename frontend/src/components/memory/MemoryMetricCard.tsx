import React from "react";

interface MemoryMetricCardProps {
  label: string;
  value: string;
  subtitle?: string;
  positive?: boolean;
}

export const MemoryMetricCard: React.FC<MemoryMetricCardProps> = ({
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
