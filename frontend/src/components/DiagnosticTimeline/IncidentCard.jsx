import { Fragment, useState } from "react";
import AnomalyBadge from "./AnomalyBadge";
import MTTDDisplay from "./MTTDDisplay";

const HOP_COLORS = { order: "text-blue-400", inventory: "text-purple-400", payment: "text-green-400" };
const LEVEL_COLORS = { INFO: "text-gray-400", WARNING: "text-yellow-400", ERROR: "text-red-400" };

export default function IncidentCard({ incident }) {
  const [expanded, setExpanded] = useState(false);
  const { correlation_id, packets, anomalies, mttd_ms } = incident;
  const hasAnomaly = anomalies.length > 0;
  const hasFault = packets.some((packet) => packet.event_type === "fault_applied");
  const sortedPackets = [...packets].sort((a, b) => a.timestamp_epoch - b.timestamp_epoch);

  return (
    <div className={`border rounded-lg p-3 mb-2 text-xs ${hasAnomaly ? "border-red-800 bg-red-950/20" : "border-gray-800 bg-gray-900"}`}>
      <div className="flex items-center justify-between mb-1">
        <span className="text-gray-500 font-mono">{correlation_id.slice(0, 8)}…</span>
        {hasFault && <MTTDDisplay mttd_ms={mttd_ms} />}
      </div>
      <div className="flex gap-1 items-center mb-2">
        {["order", "inventory", "payment"].map((svc, i) => {
          const pkts = sortedPackets.filter(p => p.service === svc);
          const hasError = pkts.some(p => p.level === "ERROR");
          return (
            <Fragment key={svc}>
              <span className={`${HOP_COLORS[svc]} ${hasError ? "line-through opacity-60" : ""}`}>{svc}</span>
              {i < 2 && <span className="text-gray-600">→</span>}
            </Fragment>
          );
        })}
      </div>
      {anomalies.length > 0 && (
        <div className="flex flex-wrap gap-1 mb-2">
          {anomalies.map((a) => <AnomalyBadge key={a.anomaly_id} anomaly={a} />)}
        </div>
      )}
      <button onClick={() => setExpanded(e => !e)} className="text-gray-600 hover:text-gray-400">
        {expanded ? "▲ Hide" : `▼ Show ${sortedPackets.length} events`}
      </button>
      {expanded && (
        <div className="mt-2 flex flex-col gap-0.5 max-h-48 overflow-y-auto">
          {sortedPackets.map((p) => (
            <div key={p.packet_id} className="flex gap-2">
              <span className="text-gray-600">{new Date(p.timestamp_epoch * 1000).toISOString().slice(11, 23)}</span>
              <span className={HOP_COLORS[p.service]}>{p.service}</span>
              <span className={LEVEL_COLORS[p.level]}>{p.level}</span>
              <span className="text-gray-500">{p.event_type}</span>
              {p.latency_ms != null && <span className="text-yellow-600">{p.latency_ms.toFixed(0)}ms</span>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
