import React, { createContext, useContext, useMemo } from "react";
import { correlationMapper } from "../utils/correlationMapper";

const TelemetryContext = createContext(null);

export function TelemetryProvider({ messages, children }) {
  const incidentMap = useMemo(() => correlationMapper(messages), [messages]);

  const serviceStats = useMemo(() => {
    const stats = { order: { total: 0, errors: 0, latencies: [] },
                    inventory: { total: 0, errors: 0, latencies: [] },
                    payment: { total: 0, errors: 0, latencies: [] } };
    for (const msg of messages) {
      if (msg.type !== "log_packet" || !msg.packet) continue;
      const p = msg.packet;
      if (!stats[p.service]) continue;
      stats[p.service].total++;
      if (p.level === "ERROR") stats[p.service].errors++;
      if (p.latency_ms != null) stats[p.service].latencies.push(p.latency_ms);
    }
    return Object.fromEntries(
      Object.entries(stats).map(([svc, s]) => [svc, {
        service: svc,
        total: s.total,
        errors: s.errors,
        error_rate: s.total > 0 ? s.errors / s.total : 0,
        avg_latency_ms: s.latencies.length > 0
          ? s.latencies.reduce((a, b) => a + b, 0) / s.latencies.length
          : 0,
      }])
    );
  }, [messages]);

  return (
    <TelemetryContext.Provider value={{ incidentMap, serviceStats, messages }}>
      {children}
    </TelemetryContext.Provider>
  );
}

export function useTelemetry() {
  return useContext(TelemetryContext);
}
