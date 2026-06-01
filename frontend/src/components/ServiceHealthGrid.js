import React from "react";
import { useTelemetry } from "../context/TelemetryContext";

function rateColor(rate) {
  if (rate < 0.05) return "text-green-400";
  if (rate < 0.2) return "text-yellow-400";
  return "text-red-400";
}

export default function ServiceHealthGrid() {
  const { serviceStats } = useTelemetry();
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
      <h2 className="text-sm font-bold text-cyan-400 uppercase tracking-widest mb-3">Service Health</h2>
      <div className="grid grid-cols-3 gap-2">
        {["order", "inventory", "payment"].map((svc) => {
          const s = serviceStats[svc] || { error_rate: 0, avg_latency_ms: 0, total: 0 };
          return (
            <div key={svc} className="bg-gray-800 rounded p-2 text-xs">
              <p className="text-gray-400 font-bold mb-1">{svc}</p>
              <p className={`text-lg font-bold ${rateColor(s.error_rate)}`}>
                {(s.error_rate * 100).toFixed(1)}%
              </p>
              <p className="text-gray-500">error rate</p>
              <p className="text-gray-300 mt-1">{s.avg_latency_ms.toFixed(0)}ms</p>
              <p className="text-gray-500">avg latency</p>
              <p className="text-gray-600 mt-1">{s.total} reqs</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
