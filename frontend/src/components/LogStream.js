import React, { useState, useRef, useEffect } from "react";
import { useTelemetry } from "../context/TelemetryContext";

const LEVEL_COLORS = { INFO: "text-gray-400", WARNING: "text-yellow-400", ERROR: "text-red-400" };

export default function LogStream() {
  const { messages } = useTelemetry();
  const [paused, setPaused] = useState(false);
  const [displayed, setDisplayed] = useState([]);
  const bottomRef = useRef(null);

  useEffect(() => {
    if (!paused) {
      setDisplayed(messages.slice(0, 100));
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, paused]);

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 h-full flex flex-col">
      <div className="flex items-center justify-between mb-2">
        <h2 className="text-sm font-bold text-cyan-400 uppercase tracking-widest">Log Stream</h2>
        <button onClick={() => setPaused(p => !p)}
          className="text-xs text-gray-500 hover:text-gray-300 border border-gray-700 px-2 py-0.5 rounded">
          {paused ? "Resume" : "Pause"}
        </button>
      </div>
      <div className="flex-1 overflow-y-auto font-mono text-xs flex flex-col gap-0.5">
        {[...displayed].reverse().map((msg, i) => {
          if (msg.type !== "log_packet" || !msg.packet) return null;
          const p = msg.packet;
          return (
            <div key={i} className="flex gap-1 flex-wrap">
              <span className="text-gray-600">{new Date(p.timestamp_epoch * 1000).toISOString().slice(11, 19)}</span>
              <span className="text-blue-500">[{p.service}]</span>
              <span className={LEVEL_COLORS[p.level]}>{p.level}</span>
              <span className="text-gray-500">{p.event_type}</span>
              <span className="text-gray-700">{p.correlation_id.slice(0, 6)}</span>
              {p.fault_type && <span className="text-orange-500">⚡{p.fault_type}</span>}
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
