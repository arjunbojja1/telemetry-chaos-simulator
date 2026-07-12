import { correlationMapper } from "./correlationMapper";

const packet = {
  packet_id: "packet-1",
  correlation_id: "correlation-1",
  service: "order",
  timestamp_epoch: 100,
};

test("groups packets and preserves the first MTTD", () => {
  const map = correlationMapper([
    { type: "log_packet", packet, anomalies: [], mttd_ms: 42 },
    {
      type: "log_packet",
      packet: { ...packet, packet_id: "packet-2", timestamp_epoch: 101 },
      anomalies: [],
      mttd_ms: 99,
    },
  ]);

  const incident = map.get("correlation-1");
  expect(incident.packets).toHaveLength(2);
  expect(incident.first_seen).toBe(100);
  expect(incident.last_seen).toBe(101);
  expect(incident.mttd_ms).toBe(42);
});

test("does not duplicate the same anomaly", () => {
  const anomaly = { anomaly_id: "anomaly-1", rule_name: "LATENCY_SPIKE_DETECTED" };
  const map = correlationMapper([
    { type: "log_packet", packet, anomalies: [anomaly], mttd_ms: null },
    {
      type: "log_packet",
      packet: { ...packet, packet_id: "packet-2" },
      anomalies: [anomaly],
      mttd_ms: null,
    },
  ]);

  expect(map.get("correlation-1").anomalies).toHaveLength(1);
});
