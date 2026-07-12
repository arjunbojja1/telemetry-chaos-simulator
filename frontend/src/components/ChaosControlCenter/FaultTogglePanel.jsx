import { useState } from "react";

const SERVICES = ["order", "inventory", "payment"];
const FAULTS = [
  { id: "latency_spike", label: "Latency Spike" },
  { id: "network_drop", label: "Network Drop" },
  { id: "schema_corruption", label: "Schema Corruption" },
];

export default function FaultTogglePanel({ onCreateScenario }) {
  const [service, setService] = useState("order");
  const [fault, setFault] = useState("latency_spike");
  const [minDelay, setMinDelay] = useState(2000);
  const [maxDelay, setMaxDelay] = useState(5000);
  const [dropProb, setDropProb] = useState(1.0);
  const [corruptFields, setCorruptFields] = useState("quantity");
  const [duration, setDuration] = useState(60);

  const isValid =
    duration >= 5 && duration <= 3600 &&
    (fault !== "latency_spike" || (minDelay > 0 && maxDelay >= minDelay)) &&
    (fault !== "network_drop" || (dropProb > 0 && dropProb <= 1)) &&
    (fault !== "schema_corruption" || corruptFields.trim().length > 0);

  const handleInject = () => {
    const config = {
      target_service: service,
      fault_type: fault,
      enabled: true,
      min_delay_ms: fault === "latency_spike" ? minDelay : 0,
      max_delay_ms: fault === "latency_spike" ? maxDelay : 0,
      drop_probability: fault === "network_drop" ? dropProb : 0.0,
      corrupt_fields: fault === "schema_corruption"
        ? corruptFields.split(",").map((f) => f.trim())
        : [],
      duration_seconds: duration,
    };
    onCreateScenario(config);
  };

  return (
    <div className="flex flex-col gap-2">
      <div className="flex gap-2">
        {SERVICES.map((s) => (
          <button key={s} onClick={() => setService(s)}
            className={`px-2 py-1 text-xs rounded border ${service === s ? "border-cyan-500 text-cyan-400" : "border-gray-700 text-gray-500"}`}>
            {s}
          </button>
        ))}
      </div>
      <div className="flex gap-2 flex-wrap">
        {FAULTS.map((f) => (
          <button key={f.id} onClick={() => setFault(f.id)}
            className={`px-2 py-1 text-xs rounded border ${fault === f.id ? "border-orange-500 text-orange-400" : "border-gray-700 text-gray-500"}`}>
            {f.label}
          </button>
        ))}
      </div>
      {fault === "latency_spike" && (
        <div className="text-xs text-gray-400">
          Delay range: <input type="number" value={minDelay} onChange={e => setMinDelay(+e.target.value)}
            className="w-16 bg-gray-800 border border-gray-700 rounded px-1 mx-1" />
          — <input type="number" value={maxDelay} onChange={e => setMaxDelay(+e.target.value)}
            className="w-16 bg-gray-800 border border-gray-700 rounded px-1 mx-1" /> ms
        </div>
      )}
      {fault === "network_drop" && (
        <div className="text-xs text-gray-400">
          Drop probability: <input type="number" step="0.1" min="0" max="1" value={dropProb}
            onChange={e => setDropProb(+e.target.value)}
            className="w-16 bg-gray-800 border border-gray-700 rounded px-1 mx-1" />
        </div>
      )}
      {fault === "schema_corruption" && (
        <div className="text-xs text-gray-400">
          Fields to corrupt (comma-separated): <input type="text" value={corruptFields}
            onChange={e => setCorruptFields(e.target.value)}
            className="w-32 bg-gray-800 border border-gray-700 rounded px-1 mx-1" />
        </div>
      )}
      <div className="text-xs text-gray-400">
        Auto-clear after
        <input aria-label="Fault duration in seconds" type="number" min="5" max="3600"
          value={duration} onChange={e => setDuration(+e.target.value)}
          className="w-20 bg-gray-800 border border-gray-700 rounded px-1 mx-2" />
        seconds
      </div>
      <button onClick={handleInject} disabled={!isValid}
        className="bg-orange-600 hover:bg-orange-500 disabled:opacity-40 text-white text-xs font-bold py-1.5 px-3 rounded mt-1">
        Inject Fault →
      </button>
    </div>
  );
}
