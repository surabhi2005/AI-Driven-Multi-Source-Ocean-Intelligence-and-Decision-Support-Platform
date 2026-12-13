import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
    Flame,
    ShieldAlert,
    ShieldCheck,
    AlertTriangle,
    RefreshCw,
    MapPin,
    Clock,
    CheckCircle,
    Plus,
    X,
} from "lucide-react";

import { getAlerts, createAlert, resolveAlert } from "../services/authorityService";
import "./authority-pages.css";


// ============================================================
// CONSTANTS
// ============================================================

const SEV_LEVELS  = ["LOW", "MEDIUM", "HIGH", "EXTREME"];
const DOT_CLASS   = { LOW: "dot-low", MEDIUM: "dot-medium", HIGH: "dot-high", EXTREME: "dot-extreme" };
const SEV_CLASS   = { LOW: "sev-low", MEDIUM: "sev-medium", HIGH: "sev-high", EXTREME: "sev-extreme" };

const EMPTY_FORM  = {
    title: "", severity: "HIGH", description: "",
    latitude: "", longitude: "", risk_score: "",
};


// ============================================================
// HELPERS
// ============================================================

const formatDate = (v) => {
    if (!v) return "--";
    const d = new Date(v);
    return isNaN(d.getTime()) ? v : d.toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
};

const fmtCoord = (lat, lon) => {
    if (lat == null || lon == null) return null;
    const ld  = Number(lat)  >= 0 ? "N" : "S";
    const lod = Number(lon) >= 0 ? "E" : "W";
    return `${Math.abs(Number(lat)).toFixed(2)}° ${ld} · ${Math.abs(Number(lon)).toFixed(2)}° ${lod}`;
};


// ============================================================
// COMPONENT
// ============================================================

const AlertCommand = () => {

    const [alerts,     setAlerts]     = useState([]);
    const [loading,    setLoading]    = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [error,      setError]      = useState("");
    const [sevFilter,  setSevFilter]  = useState("ALL");
    const [statFilter, setStatFilter] = useState("ALL");
    const [showModal,  setShowModal]  = useState(false);
    const [form,       setForm]       = useState(EMPTY_FORM);
    const [submitting, setSubmitting] = useState(false);
    const [formError,  setFormError]  = useState("");
    const [resolving,  setResolving]  = useState(null);


    // --------------------------------------------------------
    // FETCH
    // --------------------------------------------------------

    const fetchAlerts = useCallback(async () => {
        try {
            setError("");
            const res = await getAlerts({ limit: 200 });
            if (res.data?.success)
                setAlerts(Array.isArray(res.data.alerts) ? res.data.alerts : []);
            else
                setError(res.data?.message || "Failed to load alerts.");
        } catch (err) {
            setError(err.response?.data?.message || err.message || "Failed to load alerts.");
        }
    }, []);

    useEffect(() => {
        const init = async () => {
            setLoading(true);
            await fetchAlerts();
            setLoading(false);
        };
        init();
    }, [fetchAlerts]);

    const handleRefresh = async () => {
        setRefreshing(true);
        await fetchAlerts();
        setRefreshing(false);
    };


    // --------------------------------------------------------
    // DERIVED
    // --------------------------------------------------------

    const filtered = useMemo(() => {
        return alerts.filter(a => {
            const sevOk  = sevFilter  === "ALL" || a.severity === sevFilter;
            const statOk = statFilter === "ALL" || a.status   === statFilter;
            return sevOk && statOk;
        });
    }, [alerts, sevFilter, statFilter]);

    const activeCount  = alerts.filter(a => a.status   === "ACTIVE").length;
    const extremeCount = alerts.filter(a => a.severity === "EXTREME").length;
    const highCount    = alerts.filter(a => a.severity === "HIGH").length;
    const resolvedCount = alerts.filter(a => a.status  === "RESOLVED").length;


    // --------------------------------------------------------
    // CREATE ALERT
    // --------------------------------------------------------

    const handleSubmit = async (e) => {
        e.preventDefault();
        setFormError("");

        if (!form.title.trim()) { setFormError("Title is required."); return; }

        setSubmitting(true);
        try {
            const payload = {
                title:       form.title.trim(),
                severity:    form.severity,
                description: form.description.trim() || undefined,
                latitude:    form.latitude  !== "" ? parseFloat(form.latitude)  : undefined,
                longitude:   form.longitude !== "" ? parseFloat(form.longitude) : undefined,
                risk_score:  form.risk_score !== "" ? parseFloat(form.risk_score) : undefined,
            };
            const res = await createAlert(payload);
            if (res.data?.success) {
                setAlerts(prev => [res.data.alert, ...prev]);
                setShowModal(false);
                setForm(EMPTY_FORM);
            } else {
                setFormError(res.data?.message || "Failed to create alert.");
            }
        } catch (err) {
            setFormError(err.response?.data?.message || err.message || "Failed to create alert.");
        } finally {
            setSubmitting(false);
        }
    };


    // --------------------------------------------------------
    // RESOLVE ALERT
    // --------------------------------------------------------

    const handleResolve = async (id) => {
        setResolving(id);
        try {
            const res = await resolveAlert(id);
            if (res.data?.success) {
                setAlerts(prev => prev.map(a => a.id === id ? res.data.alert : a));
            }
        } catch (err) {
            console.error("Resolve error:", err);
        } finally {
            setResolving(null);
        }
    };


    // --------------------------------------------------------
    // RENDER
    // --------------------------------------------------------

    return (
        <div className="authority-page">


            {/* ================================================
                HEADER
            ================================================ */}

            <div className="authority-header">
                <div>
                    <div className="page-eyebrow">MARINE AUTHORITY</div>
                    <h1>Alert Command</h1>
                    <p>
                        Monitor active ocean hazard alerts, issue new warnings,
                        and resolve conditions as they clear.
                    </p>
                </div>
                <div className="authority-header-actions">
                    <div className="live-data-badge">
                        <span className="live-dot" />
                        Live Data
                    </div>
                    <button className="refresh-btn" onClick={handleRefresh} disabled={refreshing}>
                        <RefreshCw size={16} className={refreshing ? "spin" : ""} />
                        {refreshing ? "Refreshing..." : "Refresh"}
                    </button>
                    <button className="auth-primary-btn" onClick={() => { setShowModal(true); setFormError(""); setForm(EMPTY_FORM); }}>
                        <Plus size={16} />
                        Issue Alert
                    </button>
                </div>
            </div>


            {/* ================================================
                ERROR
            ================================================ */}

            {error && (
                <div className="authority-error">
                    <AlertTriangle size={18} />
                    <div><strong>Error</strong>{error}</div>
                </div>
            )}


            {/* ================================================
                STAT CARDS
            ================================================ */}

            <div className="authority-stats-grid">

                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-red"><Flame size={20} /></div>
                        <span className={`stat-card-badge ${activeCount > 0 ? "badge-danger" : "badge-safe"}`}>
                            {activeCount > 0 ? "Active" : "Clear"}
                        </span>
                    </div>
                    <div className="stat-card-value">{loading ? "--" : activeCount}</div>
                    <div className="stat-card-label">Active Alerts</div>
                    <div className="stat-card-sub">Require monitoring</div>
                </div>

                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-red"><AlertTriangle size={20} /></div>
                        <span className={`stat-card-badge ${extremeCount > 0 ? "badge-danger" : "badge-safe"}`}>
                            {extremeCount > 0 ? "Critical" : "None"}
                        </span>
                    </div>
                    <div className="stat-card-value">{loading ? "--" : extremeCount}</div>
                    <div className="stat-card-label">Extreme Severity</div>
                    <div className="stat-card-sub">Immediate action needed</div>
                </div>

                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-orange"><ShieldAlert size={20} /></div>
                        <span className={`stat-card-badge ${highCount > 0 ? "badge-warning" : "badge-safe"}`}>
                            {highCount > 0 ? "Elevated" : "Normal"}
                        </span>
                    </div>
                    <div className="stat-card-value">{loading ? "--" : highCount}</div>
                    <div className="stat-card-label">High Severity</div>
                    <div className="stat-card-sub">Hazardous conditions</div>
                </div>

                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-teal"><ShieldCheck size={20} /></div>
                        <span className="stat-card-badge badge-safe">Resolved</span>
                    </div>
                    <div className="stat-card-value">{loading ? "--" : resolvedCount}</div>
                    <div className="stat-card-label">Resolved Alerts</div>
                    <div className="stat-card-sub">Conditions cleared</div>
                </div>

            </div>


            {/* ================================================
                ALERT LIST PANEL
            ================================================ */}

            <div className="auth-panel">

                <div className="auth-panel-header">
                    <div className="auth-panel-title">
                        <Flame size={16} />
                        All Alerts
                    </div>
                    <span className="auth-panel-count">{filtered.length} records</span>
                </div>

                <div className="auth-filter-bar">
                    <select className="auth-filter-select" value={statFilter} onChange={e => setStatFilter(e.target.value)}>
                        <option value="ALL">All statuses</option>
                        <option value="ACTIVE">Active</option>
                        <option value="RESOLVED">Resolved</option>
                    </select>
                    <select className="auth-filter-select" value={sevFilter} onChange={e => setSevFilter(e.target.value)}>
                        <option value="ALL">All severities</option>
                        {SEV_LEVELS.map(s => <option key={s} value={s}>{s}</option>)}
                    </select>
                </div>

                {loading ? (
                    <div className="authority-loading">
                        <RefreshCw size={22} className="spin" />
                        <span>Loading alerts...</span>
                    </div>
                ) : filtered.length === 0 ? (
                    <div className="authority-empty">
                        <ShieldCheck size={32} />
                        <span>No alerts match the current filters.</span>
                    </div>
                ) : (
                    <div className="alert-list">
                        {filtered.map(alert => {
                            const sev = (alert.severity || "LOW").toUpperCase();
                            const coord = fmtCoord(alert.latitude, alert.longitude);
                            return (
                                <div className="alert-row" key={alert.id}>

                                    <div className="alert-row-left">
                                        <div className={`alert-sev-dot ${DOT_CLASS[sev] || "dot-low"}`} />
                                        <div className="alert-body">
                                            <span className="alert-title">{alert.title}</span>
                                            {alert.description && (
                                                <span className="alert-desc">{alert.description}</span>
                                            )}
                                            <div className="alert-meta">
                                                <span className="alert-meta-item">
                                                    <Clock size={11} />
                                                    {formatDate(alert.created_at)}
                                                </span>
                                                {coord && (
                                                    <span className="alert-meta-item">
                                                        <MapPin size={11} />
                                                        {coord}
                                                    </span>
                                                )}
                                                {alert.risk_score != null && (
                                                    <span className="alert-meta-item">
                                                        Score: {Number(alert.risk_score).toFixed(1)}
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                    </div>

                                    <div className="alert-row-right">
                                        <span className={`sev-badge ${SEV_CLASS[sev] || "sev-low"}`}>{sev}</span>
                                        <span className={`status-badge status-${(alert.status || "active").toLowerCase()}`}>
                                            {alert.status}
                                        </span>
                                        {alert.status === "ACTIVE" && (
                                            <button
                                                className="resolve-btn"
                                                onClick={() => handleResolve(alert.id)}
                                                disabled={resolving === alert.id}
                                            >
                                                <CheckCircle size={13} />
                                                {resolving === alert.id ? "Resolving..." : "Resolve"}
                                            </button>
                                        )}
                                    </div>

                                </div>
                            );
                        })}
                    </div>
                )}

            </div>


            {/* ================================================
                CREATE ALERT MODAL
            ================================================ */}

            {showModal && (
                <div className="auth-modal-overlay" onClick={e => { if (e.target === e.currentTarget) setShowModal(false); }}>
                    <div className="auth-modal">

                        <div className="auth-modal-header">
                            <h2>Issue New Alert</h2>
                            <button className="auth-modal-close" onClick={() => setShowModal(false)}>
                                <X size={16} />
                            </button>
                        </div>

                        <form onSubmit={handleSubmit}>
                            <div className="auth-modal-body">

                                {formError && <div className="auth-form-error">{formError}</div>}

                                <div className="auth-form-group">
                                    <label>Alert Title *</label>
                                    <input
                                        className="auth-form-input"
                                        type="text"
                                        placeholder="e.g. High Wave Warning — Bay of Bengal"
                                        value={form.title}
                                        onChange={e => setForm(f => ({ ...f, title: e.target.value }))}
                                    />
                                </div>

                                <div className="auth-form-group">
                                    <label>Severity *</label>
                                    <select
                                        className="auth-form-select"
                                        value={form.severity}
                                        onChange={e => setForm(f => ({ ...f, severity: e.target.value }))}
                                    >
                                        {SEV_LEVELS.map(s => <option key={s} value={s}>{s}</option>)}
                                    </select>
                                </div>

                                <div className="auth-form-group">
                                    <label>Description</label>
                                    <textarea
                                        className="auth-form-textarea"
                                        placeholder="Describe the hazard and recommended actions..."
                                        value={form.description}
                                        onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                                    />
                                </div>

                                <div className="auth-form-row">
                                    <div className="auth-form-group">
                                        <label>Latitude</label>
                                        <input
                                            className="auth-form-input"
                                            type="number"
                                            step="any"
                                            placeholder="e.g. 12.34"
                                            value={form.latitude}
                                            onChange={e => setForm(f => ({ ...f, latitude: e.target.value }))}
                                        />
                                    </div>
                                    <div className="auth-form-group">
                                        <label>Longitude</label>
                                        <input
                                            className="auth-form-input"
                                            type="number"
                                            step="any"
                                            placeholder="e.g. 80.27"
                                            value={form.longitude}
                                            onChange={e => setForm(f => ({ ...f, longitude: e.target.value }))}
                                        />
                                    </div>
                                </div>

                                <div className="auth-form-group">
                                    <label>Risk Score (0–100)</label>
                                    <input
                                        className="auth-form-input"
                                        type="number"
                                        min="0"
                                        max="100"
                                        step="0.1"
                                        placeholder="e.g. 78.5"
                                        value={form.risk_score}
                                        onChange={e => setForm(f => ({ ...f, risk_score: e.target.value }))}
                                    />
                                </div>

                            </div>

                            <div className="auth-modal-footer">
                                <button type="button" className="auth-cancel-btn" onClick={() => setShowModal(false)}>
                                    Cancel
                                </button>
                                <button type="submit" className="auth-submit-btn" disabled={submitting}>
                                    {submitting ? <><RefreshCw size={14} className="spin" /> Issuing...</> : <><Plus size={14} /> Issue Alert</>}
                                </button>
                            </div>
                        </form>

                    </div>
                </div>
            )}


        </div>
    );
};

export default AlertCommand;
