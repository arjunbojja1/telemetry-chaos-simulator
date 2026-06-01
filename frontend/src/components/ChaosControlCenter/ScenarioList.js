import React from "react";

export default function ScenarioList({ scenarios, onDelete }) {
  if (!scenarios.length) return (
    <p className="text-xs text-gray-600 border-t border-gray-800 pt-3">No active scenarios</p>
  );
  return (
    <div className="border-t border-gray-800 pt-3 flex flex-col gap-1">
      <p className="text-xs text-gray-500 uppercase tracking-widest mb-1">Active Scenarios</p>
      {scenarios.map((s) => (
        <div key={s.scenario_id} className="flex items-center justify-between text-xs bg-gray-800 px-2 py-1 rounded">
          <span className="text-orange-400">{s.fault_type}</span>
          <span className="text-gray-400">→ {s.target_service}</span>
          <button onClick={() => onDelete(s.scenario_id)}
            className="text-red-500 hover:text-red-400 ml-2">✕</button>
        </div>
      ))}
    </div>
  );
}
