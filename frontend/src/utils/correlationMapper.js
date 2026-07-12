export function correlationMapper(messages) {
  const map = new Map();

  for (const msg of messages) {
    if (msg.type !== "log_packet" || !msg.packet) continue;
    const pkt = msg.packet;
    const cid = pkt.correlation_id;

    if (!map.has(cid)) {
      map.set(cid, {
        correlation_id: cid,
        packets: [],
        anomalies: [],
        first_seen: pkt.timestamp_epoch,
        last_seen: pkt.timestamp_epoch,
        mttd_ms: null,
      });
    }

    const incident = map.get(cid);
    incident.packets.push(pkt);
    incident.first_seen = Math.min(incident.first_seen, pkt.timestamp_epoch);
    incident.last_seen = Math.max(incident.last_seen, pkt.timestamp_epoch);

    if (msg.anomalies && msg.anomalies.length > 0) {
      const knownIds = new Set(incident.anomalies.map((a) => a.anomaly_id));
      incident.anomalies.push(
        ...msg.anomalies.filter((a) => !knownIds.has(a.anomaly_id))
      );
    }

    if (msg.mttd_ms !== null && msg.mttd_ms !== undefined && incident.mttd_ms === null) {
      incident.mttd_ms = msg.mttd_ms;
    }
  }

  return map;
}
