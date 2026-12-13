import api from "./api";

export const getRiskSummary = (limit = 2000) =>
    api.get("/api/risk/summary", { params: { limit } });

export const getRiskAssessment = (params = {}) =>
    api.get("/api/risk/assess", { params });
