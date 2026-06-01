import React, { useState, useEffect } from "react";
import { chaosApi } from "../../api/chaosApi";
import FaultTogglePanel from "./FaultTogglePanel";
import LoadGeneratorPanel from "./LoadGeneratorPanel";
import ScenarioList from "./ScenarioList";

export default function ChaosControlCenter() {
  const [scenarios, setScenarios] = useState([]);

  useEffect(() => {
    chaosApi.listScenarios().then(setScenarios).catch(() => {});
  }, []);

  const handleCreate = async (config) => {
    const { v4: uuidv4 } = await import("uuid");
    const scenario = { scenario_id: uuidv4(), ...config };
    try {
      await chaosApi.createScenario(scenario);
      setScenarios((prev) => [...prev, scenario]);
    } catch (e) {
      console.error("Failed to create scenario", e);
    }
  };

  const handleDelete = async (id) => {
    try {
      await chaosApi.deleteScenario(id);
      setScenarios((prev) => prev.filter((s) => s.scenario_id !== id));
    } catch {}
  };

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 flex flex-col gap-4">
      <h2 className="text-sm font-bold text-cyan-400 uppercase tracking-widest">Chaos Control Center</h2>
      <FaultTogglePanel onCreateScenario={handleCreate} />
      <LoadGeneratorPanel />
      <ScenarioList scenarios={scenarios} onDelete={handleDelete} />
    </div>
  );
}
