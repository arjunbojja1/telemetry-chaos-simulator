import axios from "axios";

const CHAOS_URL = process.env.REACT_APP_CHAOS_API_URL || "http://localhost:8004";
const api = axios.create({ baseURL: CHAOS_URL });

export const chaosApi = {
  listScenarios: () => api.get("/scenarios").then(r => r.data),
  createScenario: (scenario) => api.post("/scenarios", scenario).then(r => r.data),
  deleteScenario: (id) => api.delete(`/scenarios/${id}`).then(r => r.data),
  startLoad: (rps) => api.post("/load/start", { rps }).then(r => r.data),
  stopLoad: () => api.post("/load/stop").then(r => r.data),
};
