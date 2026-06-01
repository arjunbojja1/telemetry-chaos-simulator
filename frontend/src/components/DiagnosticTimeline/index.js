import React from "react";
import { useTelemetry } from "../../context/TelemetryContext";
import IncidentCard from "./IncidentCard";

export default function DiagnosticTimeline() {
  const { incidentMap } = useTelemetry();
  const incidents = [...incidentMap.values()]
    .sort((a, b) => b.last_seen - a.last_seen)
    .slice(0, 50);

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 h-full overflow-y-auto">
      <h2 className="text-sm font-bold text-cyan-400 uppercase tracking-widest mb-3">
        Diagnostic Timeline {incidentMap.size > 0 && <span className="text-gray-500 font-normal">({incidentMap.size} incidents)</span>}
      </h2>
      {incidents.length === 0 && (
        <p className="text-xs text-gray-600">Waiting for telemetry events…</p>
      )}
      {incidents.map((inc) => <IncidentCard key={inc.correlation_id} incident={inc} />)}
    </div>
  );
}
