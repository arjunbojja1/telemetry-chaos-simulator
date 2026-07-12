import { useWebSocket } from "./hooks/useWebSocket";
import { TelemetryProvider } from "./context/TelemetryContext";
import ChaosControlCenter from "./components/ChaosControlCenter";
import DiagnosticTimeline from "./components/DiagnosticTimeline";
import ServiceHealthGrid from "./components/ServiceHealthGrid";
import LogStream from "./components/LogStream";

const WS_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8005/ws";

export default function App() {
  const { messages, readyState, lastError, clearMessages } = useWebSocket(WS_URL);

  return (
    <TelemetryProvider messages={messages}>
      <div className="min-h-screen bg-gray-950 text-gray-100 font-mono">
        <header className="border-b border-gray-800 px-6 py-3 flex items-center justify-between">
          <h1 className="text-lg font-bold text-cyan-400">Chaos Engineering & Telemetry Simulator</h1>
          <div className="flex items-center gap-3">
            <span className={`w-2 h-2 rounded-full ${readyState === 1 ? "bg-green-400" : "bg-red-500"}`} />
            <span className="text-xs text-gray-500">{readyState === 1 ? "WS Connected" : "Reconnecting..."}</span>
            <button onClick={clearMessages} className="text-xs text-gray-500 hover:text-gray-300 border border-gray-700 px-2 py-1 rounded">
              Clear
            </button>
          </div>
        </header>
        {lastError && (
          <div className="bg-red-950 border-b border-red-800 px-6 py-2 text-xs text-red-300">
            {lastError}
          </div>
        )}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 p-4 lg:h-[calc(100vh-57px)]">
          <div className="lg:col-span-4 flex flex-col gap-4 lg:overflow-y-auto">
            <ChaosControlCenter />
            <ServiceHealthGrid />
          </div>
          <div className="lg:col-span-5 lg:overflow-y-auto">
            <DiagnosticTimeline />
          </div>
          <div className="lg:col-span-3 lg:overflow-y-auto">
            <LogStream />
          </div>
        </div>
      </div>
    </TelemetryProvider>
  );
}
