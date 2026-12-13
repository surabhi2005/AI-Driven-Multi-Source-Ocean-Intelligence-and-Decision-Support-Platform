import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
    Radio,
    ShieldCheck,
    AlertTriangle,
    RefreshCw,
    MapPin,
    Plus,
    X,
    Anchor,
    Ship,
    Lock,
    Globe,
} from "lucide-react";

import { getZones, createZone, updateZoneStatus } from "../services/authorityService";
import "./authority-pages.css";


// ============================================================
// CONSTANTS
// ============================================================

const ZONE_TYPES   = ["FISHING", "SHIPPING", "RESTRICTED", "GENERAL"];
const ZONE_STATUSES = ["OPEN", "CAUTION", "RESTRICTED", "CLOSED"];

const ZONE_TYPE_ICON = {
    FISHING:    <Anchor size={18} />,
    SHIPPING:   <Ship   size={18} />,
    RESTRICTED: <Lock   size={18} />,
    GENERAL:    <Globe  size={18} />,
};

const ZONE_TYPE_CSS = {
    FISHING:    "zone-icon-fishing",
    SHIPPING:   "zone-icon-shipping",
    RESTRICTED: "zone-icon-restricted",
    GENERAL:    "zone-icon-general",
};

const STATUS_CSS = {
    OPEN:       "status-open",
    CAUTION:    "status-caution",
    RESTRICTED: "status-restricted",
    CLOSED:     "status-closed",
};

const EMPTY_FORM = {
    name: "", zone_type: "GENERAL", status: "OPEN",
    lat_min: "", lat_max: "", lon_min: "", lon_max: "",
    description: "",
};


// ============================================================
// HELPERS
// ============================================================

const fmtBounds = (z) =>
    `${Math.abs(z.lat_min).toFixed(2)}°${z.lat_min >= 0 ? "N" : "S"} – ` +
    `${Math.abs(z.lat_max).toFixed(2)}°${z.lat_max >= 0 ? "N" : "S"} · ` +
    `${Math.abs(z.lon_min).toFixed(2)}°${z.lon_min >= 0 ? "E" : "W"} – ` +
    `${Math.abs(z.lon_max).toFixed(2)}°${z.lon_max >= 0 ? "E" : "W"}`;


// ============================================================
// COMPONENT
// ============================================================

const ZoneManagement = () => {

    const [zones,      setZones]      = useState([]);
    const [loading,    setLoading]    = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [error,      setError]      = useState("");
    const [typeFilter, setTypeFilter] = useState("ALL");
    const [showModal,  setShowModal]  = useState(false);
    const [form,       setForm]       = useState(EMPTY_FORM);
    const [submitting, setSubmitting] = useState(false);
    const [formError,  setFormError]  = useState("");
    const [updating,   setUpdating]   = useState(null);


    // --------------------------------------------------------
    // FETCH
    // --------------------------------------------------------

    const fetchZones = useCallback(async () => {
        try {
            setError("");
            const res = await getZones({ limit: 200 });
            if (res.data?.success)
                setZones(Array.isArray(res.data.zones) ? res.data.zones : []);
            else
                setError(res.data?.message || "Failed to load zones.");
        } catch (err) {
            setError(err.response?.data?.message || err.message || "Failed to load zones.");
        }
    }, []);

    useEffect(() => {
        const init = async () => {
            setLoading(true);
            await fetchZones();
            setLoading(false);
        };
        init();
    }, [fetchZones]);

    const handleRefresh = async () => {
        setRefreshing(true);
        await fetchZones();
        setRefreshing(false);
    };


    // --------------------------------------------------------
    // DERIVED
    // --------------------------------------------------------

    const filtered = useMemo(() =>
        typeFilter === "ALL"
            ? zones
            : zones.filter(z => z.zone_type === typeFilter),
        [zones, typeFilter]
    );

    const openCount       = zones.filter(z => z.status === "OPEN").length;
    const cautionCount    = zones.filter(z => z.status === "CAUTION").length;
    const restrictedCount = zones.filter(z => z.status === "RESTRICTED").length;
    const closedCount     = zones.filter(z => z.status === "CLOSED").length;


    // --------------------------------------------------------
    // CREATE ZONE
    // --------------------------------------------------------

    const handleSubmit = async (e) => {
        e.preventDefault();
        setFormError("");

        if (!form.name.trim()) { setFormError("Zone name is required."); return; }

        const coords = ["lat_min", "lat_max", "lon_min", "lon_max"];
        for (const c of coords) {
            if (form[c] === "") { setFormError(`${c} is required.`); return; }
        }

        const latMin = parseFloat(form.lat_min);
        const latMax = parseFloat(form.lat_max);
        const lonMin = parseFloat(form.lon_min);
        const lonMax = parseFloat(form.lon_max);

        if (latMin >= latMax) { setFormError("Lat Min must be less than Lat Max."); return; }
        if (lonMin >= lonMax) { setFormError("Lon Min must be less than Lon Max."); return; }

        setSubmitting(true);
        try {
            const payload = {
                name:        form.name.trim(),
                zone_type:   form.zone_type,
                status:      form.status,
                lat_min:     latMin,
                lat_max:     latMax,
                lon_min:     lonMin,
                lon_max:     lonMax,
                description: form.description.trim() || undefined,
            };
            const res = await createZone(payload);
            if (res.data?.success) {
                setZones(prev => [res.data.zone, ...prev]);
                setShowModal(false);
                setForm(EMPTY_FORM);
            } else {
                setFormError(res.data?.message || "Failed to create zone.");
            }
        } catch (err) {
            setFormError(err.response?.data?.message || err.message || "Failed to create zone.");
        } finally {
            setSubmitting(false);
        }
    };


    // --------------------------------------------------------
    // UPDATE ZONE STATUS
    // --------------------------------------------------------

    const handleStatusChange = async (id, newStatus) => {
        setUpdating(id);
        try {
            const res = await updateZoneStatus(id, newStatus);
            if (res.data?.success) {
                setZones(prev => prev.map(z => z.id === id ? res.data.zone : z));
            }
        } catch (err) {
            console.error("Zone status update error:", err);
        } finally {
            setUpdating(null);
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
                    <h1>Zone Management</h1>
                    <p>
                        Define maritime zones, set access status, and monitor
                        conditions across fishing grounds, shipping lanes, and restricted areas.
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
                        Add Zone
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
                        <div className="stat-card-icon stat-icon-teal"><ShieldCheck size={20} /></div>
                        <span className="stat-card-badge badge-safe">Open</span>
                    </div>
                    <div className="stat-card-value">{loading ? "--" : openCount}</div>
                    <div className="stat-card-label">Open Zones</div>
                    <div className="stat-card-sub">Normal operations</div>
                </div>

                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-orange"><AlertTriangle size={20} /></div>
                        <span className={`stat-card-badge ${cautionCount > 0 ? "badge-warning" : "badge-safe"}`}>
                            {cautionCount > 0 ? "Active" : "None"}
                        </span>
                    </div>
                    <div className="stat-card-value">{loading ? "--" : cautionCount}</div>
                    <div className="stat-card-label">Caution Zones</div>
                    <div className="stat-card-sub">Elevated conditions</div>
                </div>

                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-red"><Lock size={20} /></div>
                        <span className={`stat-card-badge ${restrictedCount > 0 ? "badge-warning" : "badge-safe"}`}>
                            {restrictedCount > 0 ? "Active" : "None"}
                        </span>
                    </div>
                    <div className="stat-card-value">{loading ? "--" : restrictedCount}</div>
                    <div className="stat-card-label">Restricted Zones</div>
                    <div className="stat-card-sub">Limited access</div>
                </div>

                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-red"><Radio size={20} /></div>
                        <span className={`stat-card-badge ${closedCount > 0 ? "badge-danger" : "badge-safe"}`}>
                            {closedCount > 0 ? "Closed" : "None"}
                        </span>
                    </div>
                    <div className="stat-card-value">{loading ? "--" : closedCount}</div>
                    <div className="stat-card-label">Closed Zones</div>
                    <div className="stat-card-sub">No access permitted</div>
                </div>

            </div>


            {/* ================================================
                ZONE LIST PANEL
            ================================================ */}

            <div className="auth-panel">

                <div className="auth-panel-header">
                    <div className="auth-panel-title">
                        <Radio size={16} />
                        Maritime Zones
                    </div>
                    <span className="auth-panel-count">{filtered.length} zones</span>
                </div>

                <div className="auth-filter-bar">
                    <select className="auth-filter-select" value={typeFilter} onChange={e => setTypeFilter(e.target.value)}>
                        <option value="ALL">All zone types</option>
                        {ZONE_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                    </select>
                </div>

                {loading ? (
                    <div className="authority-loading">
                        <RefreshCw size={22} className="spin" />
                        <span>Loading zones...</span>
                    </div>
                ) : filtered.length === 0 ? (
                    <div className="authority-empty">
                        <MapPin size={32} />
                        <span>No zones defined yet.</span>
                        <span>Click "Add Zone" to define your first maritime zone.</span>
                    </div>
                ) : (
                    <div className="zone-list">
                        {filtered.map(zone => {
                            const type = (zone.zone_type || "GENERAL").toUpperCase();
                            return (
                                <div className="zone-row" key={zone.id}>

                                    <div className={`zone-type-icon ${ZONE_TYPE_CSS[type] || "zone-icon-general"}`}>
                                        {ZONE_TYPE_ICON[type] || <Globe size={18} />}
                                    </div>

                                    <div className="zone-body">
                                        <span className="zone-name">{zone.name}</span>
                                        <span className="zone-coords-text">
                                            <MapPin size={10} style={{ display: "inline", marginRight: 3 }} />
                                            {fmtBounds(zone)}
                                        </span>
                                        {zone.description && (
                                            <span className="zone-desc">{zone.description}</span>
                                        )}
                                    </div>

                                    <div className="zone-row-right">
                                        <span className="zone-type-badge">{type}</span>
                                        <span className={`status-badge ${STATUS_CSS[zone.status] || "status-open"}`}>
                                            {zone.status}
                                        </span>
                                        <select
                                            className="zone-status-select"
                                            value={zone.status}
                                            disabled={updating === zone.id}
                                            onChange={e => handleStatusChange(zone.id, e.target.value)}
                                        >
                                            {ZONE_STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
                                        </select>
                                    </div>

                                </div>
                            );
                        })}
                    </div>
                )}

            </div>


            {/* ================================================
                CREATE ZONE MODAL
            ================================================ */}

            {showModal && (
                <div className="auth-modal-overlay" onClick={e => { if (e.target === e.currentTarget) setShowModal(false); }}>
                    <div className="auth-modal">

                        <div className="auth-modal-header">
                            <h2>Add Maritime Zone</h2>
                            <button className="auth-modal-close" onClick={() => setShowModal(false)}>
                                <X size={16} />
                            </button>
                        </div>

                        <form onSubmit={handleSubmit}>
                            <div className="auth-modal-body">

                                {formError && <div className="auth-form-error">{formError}</div>}

                                <div className="auth-form-group">
                                    <label>Zone Name *</label>
                                    <input
                                        className="auth-form-input"
                                        type="text"
                                        placeholder="e.g. Northern Fishing Ground A"
                                        value={form.name}
                                        onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                                    />
                                </div>

                                <div className="auth-form-row">
                                    <div className="auth-form-group">
                                        <label>Zone Type *</label>
                                        <select
                                            className="auth-form-select"
                                            value={form.zone_type}
                                            onChange={e => setForm(f => ({ ...f, zone_type: e.target.value }))}
                                        >
                                            {ZONE_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                                        </select>
                                    </div>
                                    <div className="auth-form-group">
                                        <label>Initial Status *</label>
                                        <select
                                            className="auth-form-select"
                                            value={form.status}
                                            onChange={e => setForm(f => ({ ...f, status: e.target.value }))}
                                        >
                                            {ZONE_STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
                                        </select>
                                    </div>
                                </div>

                                <div className="auth-form-row">
                                    <div className="auth-form-group">
                                        <label>Lat Min *</label>
                                        <input
                                            className="auth-form-input"
                                            type="number" step="any"
                                            placeholder="e.g. 8.00"
                                            value={form.lat_min}
                                            onChange={e => setForm(f => ({ ...f, lat_min: e.target.value }))}
                                        />
                                    </div>
                                    <div className="auth-form-group">
                                        <label>Lat Max *</label>
                                        <input
                                            className="auth-form-input"
                                            type="number" step="any"
                                            placeholder="e.g. 14.00"
                                            value={form.lat_max}
                                            onChange={e => setForm(f => ({ ...f, lat_max: e.target.value }))}
                                        />
                                    </div>
                                </div>

                                <div className="auth-form-row">
                                    <div className="auth-form-group">
                                        <label>Lon Min *</label>
                                        <input
                                            className="auth-form-input"
                                            type="number" step="any"
                                            placeholder="e.g. 76.00"
                                            value={form.lon_min}
                                            onChange={e => setForm(f => ({ ...f, lon_min: e.target.value }))}
                                        />
                                    </div>
                                    <div className="auth-form-group">
                                        <label>Lon Max *</label>
                                        <input
                                            className="auth-form-input"
                                            type="number" step="any"
                                            placeholder="e.g. 82.00"
                                            value={form.lon_max}
                                            onChange={e => setForm(f => ({ ...f, lon_max: e.target.value }))}
                                        />
                                    </div>
                                </div>

                                <div className="auth-form-group">
                                    <label>Description</label>
                                    <textarea
                                        className="auth-form-textarea"
                                        placeholder="Optional notes about this zone..."
                                        value={form.description}
                                        onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                                    />
                                </div>

                            </div>

                            <div className="auth-modal-footer">
                                <button type="button" className="auth-cancel-btn" onClick={() => setShowModal(false)}>
                                    Cancel
                                </button>
                                <button type="submit" className="auth-submit-btn" disabled={submitting}>
                                    {submitting ? <><RefreshCw size={14} className="spin" /> Saving...</> : <><Plus size={14} /> Add Zone</>}
                                </button>
                            </div>
                        </form>

                    </div>
                </div>
            )}


        </div>
    );
};

export default ZoneManagement;
