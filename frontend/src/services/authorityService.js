import api from "./api";

// ── ALERTS ──────────────────────────────────────────────────

export const getAlerts  = (params = {}) => api.get("/api/authority/alerts",  { params });
export const createAlert = (data)        => api.post("/api/authority/alerts", data);
export const resolveAlert = (id)         => api.patch(`/api/authority/alerts/${id}/resolve`);

// ── ZONES ───────────────────────────────────────────────────

export const getZones        = (params = {}) => api.get("/api/authority/zones",              { params });
export const createZone      = (data)        => api.post("/api/authority/zones",             data);
export const updateZoneStatus = (id, status) => api.patch(`/api/authority/zones/${id}/status`, { status });
