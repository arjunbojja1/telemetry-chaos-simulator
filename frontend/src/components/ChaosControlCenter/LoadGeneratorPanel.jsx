import { useState } from "react";
import { chaosApi } from "../../api/chaosApi";

export default function LoadGeneratorPanel() {
  const [rps, setRps] = useState(10);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState(null);

  const handleStart = async () => {
    setError(null);
    try {
      await chaosApi.startLoad(rps);
      setRunning(true);
    } catch {
      setError("Could not start load generation");
    }
  };
  const handleStop = async () => {
    setError(null);
    try {
      await chaosApi.stopLoad();
      setRunning(false);
    } catch {
      setError("Could not stop load generation");
    }
  };

  return (
    <div className="flex flex-col gap-2 border-t border-gray-800 pt-3">
      <div className="flex items-center gap-2 text-xs text-gray-400">
        <span>Load:</span>
        <input type="range" min={1} max={100} value={rps} onChange={e => setRps(+e.target.value)}
          className="flex-1" />
        <span className="text-cyan-400 w-12">{rps} RPS</span>
      </div>
      <div className="flex gap-2">
        <button disabled={running} onClick={handleStart}
          className="bg-green-700 hover:bg-green-600 disabled:opacity-40 text-white text-xs py-1 px-3 rounded">
          Start Load
        </button>
        <button disabled={!running} onClick={handleStop}
          className="bg-red-700 hover:bg-red-600 disabled:opacity-40 text-white text-xs py-1 px-3 rounded">
          Stop Load
        </button>
        {running && <span className="text-xs text-green-400 animate-pulse">● Generating {rps} RPS</span>}
      </div>
      {error && <p role="alert" className="text-xs text-red-400">{error}</p>}
    </div>
  );
}
