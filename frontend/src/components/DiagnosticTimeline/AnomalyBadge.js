import React from "react";

const SEVERITY_COLORS = {
  low: "bg-blue-900 text-blue-300 border-blue-700",
  medium: "bg-yellow-900 text-yellow-300 border-yellow-700",
  high: "bg-orange-900 text-orange-300 border-orange-700",
  critical: "bg-red-900 text-red-300 border-red-700",
};

export default function AnomalyBadge({ anomaly }) {
  return (
    <span title={JSON.stringify(anomaly.detail, null, 2)}
      className={`text-xs px-1.5 py-0.5 rounded border font-semibold cursor-help ${SEVERITY_COLORS[anomaly.severity] || SEVERITY_COLORS.low}`}>
      {anomaly.rule_name.replace(/_/g, " ")}
    </span>
  );
}
