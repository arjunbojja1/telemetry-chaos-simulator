import { useState, useEffect } from "react";
import { chaosApi } from "../../api/chaosApi";
import FaultTogglePanel from "./FaultTogglePanel";
import LoadGeneratorPanel from "./LoadGeneratorPanel";
import ScenarioList from "./ScenarioList";

export default function ChaosControlCenter() {
  const [scenarios, setScenarios] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    chaosApi.listScenarios()
      .then(setScenarios)
      .catch(() => setError("Could not load active scenarios"));
  }, []);

  const handleCreate = async (config) => {
    const scenario = { scenario_id: crypto.randomUUID(), ...config };
    setError(null);
    try {
      const created = await chaosApi.createScenario(scenario);
      setScenarios((prev) => [...prev, created]);
    } catch {
      setError("Fault injection failed. The target may already have an active scenario.");
    }
  };

  const handleDelete = async (id) => {
    setError(null);
    try {
      await chaosApi.deleteScenario(id);
      setScenarios((prev) => prev.filter((s) => s.scenario_id !== id));
    } catch {
      setError("Could not clear the target fault. Retry before sending more traffic.");
    }
  };

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 flex flex-col gap-4">
      <h2 className="text-sm font-bold text-cyan-400 uppercase tracking-widest">Chaos Control Center</h2>
      {error && <p role="alert" className="text-xs text-red-400">{error}</p>}
      <FaultTogglePanel onCreateScenario={handleCreate} />
      <LoadGeneratorPanel />
      <ScenarioList scenarios={scenarios} onDelete={handleDelete} />
    </div>
  );
}
