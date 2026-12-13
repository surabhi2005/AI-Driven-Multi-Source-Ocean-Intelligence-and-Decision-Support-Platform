import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
    ShieldAlert,
    ShieldCheck,
    AlertTriangle,
    Flame,
    RefreshCw,
    MapPin,
    Clock,
    Waves,
    Wind,
    Thermometer,
    Navigation,
    Info,
    CheckCircle,
} from "lucide-react";

import { getRiskSummary, getRiskAssessment } from "../services/riskService";
import "./risk-analysis.css";


// ============================================================
// HELPERS
// ============================================================

const LEVEL_ORDER = ["LOW", "MEDIUM", "HIGH", "EXTREME"];

const LEVEL_META = {
    LOW: {
        label:       "Low Risk",
        advice:      "Conditions are within safe operating parameters. Standard precautions apply.",
        icon:        <ShieldCheck size={20} />,
        badgeClass:  "risk-low",
        bannerClass: "risk-banner-low",
        fillClass:   "fill-low",
        scoreClass:  "score-low",
        labelClass:  "label-low",
    },
    MEDIUM: {
        label:       "Medium Risk",
        advice:      "Elevated conditions detected. Exercise caution and monitor updates closely.",
        icon:        <AlertTriangle size={20} />,
        badgeClass:  "risk-medium",
        bannerClass: "risk-banner-medium",
        fillClass:   "fill-medium",
        scoreClass:  "score-medium",
        labelClass:  "label-medium",
    },
    HIGH: {
        label:       "High Risk",
        advice:      "Hazardous conditions present. Non-essential operations should be postponed.",
        icon:        <ShieldAlert size={20} />,
        badgeClass:  "risk-high",
        bannerClass: "risk-banner-high",
        fillClass:   "fill-high",
        scoreClass:  "score-high",
        labelClass:  "label-high",
    },
    EXTREME: {
        label:       "Extreme Risk",
        advice:      "Dangerous conditions. All marine operations should cease until conditions improve.",
        icon:        <Flame size={20} />,
        badgeClass:  "risk-extreme",
        bannerClass: "risk-banner-extreme",
        fillClass:   "fill-extreme",
        scoreClass:  "score-extreme",
        labelClass:  "label-extreme",
    },
};

const SIGNAL_META = [
    {
        key:        "wave_height",
        label:      "Wave Height",
        unit:       "m",
        icon:       <Waves size={15} />,
        safe:       2.0,
        warn:       3.5,
        plainName:  "Waves",
        whatItMeans: "High waves make boarding, docking, and open-water navigation dangerous. Above 3.5 m, most small vessels should not operate.",
        action:     "Check vessel wave tolerance before departure.",
    },
    {
        key:        "wind_speed",
        label:      "Wind Speed",
        unit:       "m/s",
        icon:       <Wind size={15} />,
        safe:       10.0,
        warn:       17.0,
        plainName:  "Wind",
        whatItMeans: "Strong winds reduce vessel control and increase capsizing risk. Above 17 m/s (Beaufort 7), conditions are dangerous for most marine craft.",
        action:     "Delay departure or seek sheltered routes.",
    },
    {
        key:        "sst_anomaly",
        label:      "Sea Temperature Shift",
        unit:       "°C",
        icon:       <Thermometer size={15} />,
        safe:       1.5,
        warn:       3.0,
        plainName:  "Sea Temp. Shift",
        whatItMeans: "A large shift in sea surface temperature from normal often signals an approaching storm system, strong upwelling, or unusual current activity in the area.",
        action:     "Monitor weather forecasts — conditions may deteriorate.",
    },
    {
        key:        "current_speed",
        label:      "Current Speed",
        unit:       "m/s",
        icon:       <Navigation size={15} />,
        safe:       0.5,
        warn:       1.0,
        plainName:  "Currents",
        whatItMeans: "Fast ocean currents make anchoring unreliable and can push vessels off course. Above 1 m/s, fuel consumption and navigation effort increase significantly.",
        action:     "Plan route accounting for current direction and speed.",
    },
];

const getSignalStatus = (value, safe, warn) => {
    if (value == null) return "unknown";
    const v = Math.abs(Number(value));
    if (v >= warn)  return "danger";
    if (v >= safe)  return "caution";
    return "safe";
};

const formatDate = (value) => {
    if (!value) return "--";
    const d = new Date(value);
    return isNaN(d.getTime())
        ? value
        : d.toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
};

const levelOf = (level) => (LEVEL_META[(level || "LOW").toUpperCase()] || LEVEL_META.LOW);


// ============================================================
// COMPONENT
// ============================================================

const RiskAnalysis = () => {

    const [records,    setRecords]    = useState([]);
    const [summary,    setSummary]    = useState(null);
    const [loading,    setLoading]    = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [error,      setError]      = useState("");
    const [levelFilter, setLevelFilter] = useState("ALL");


    // --------------------------------------------------------
    // FETCH
    // --------------------------------------------------------

    const fetchSummary = useCallback(async () => {
        try {
            const res = await getRiskSummary(2000);
            if (res.data?.success) setSummary(res.data);
        } catch (err) {
            console.error("Risk summary error:", err);
        }
    }, []);

    const fetchRecords = useCallback(async () => {
        try {
            setError("");
            const res = await getRiskAssessment({ limit: 1000 });
            if (!res.data?.success) throw new Error(res.data?.message || "Failed to load risk data.");
            setRecords(Array.isArray(res.data.data) ? res.data.data : []);
        } catch (err) {
            console.error("Risk assess error:", err);
            setError(err.response?.data?.message || err.message || "Failed to fetch risk data.");
        }
    }, []);

    useEffect(() => {
        const load = async () => {
            setLoading(true);
            await Promise.all([fetchSummary(), fetchRecords()]);
            setLoading(false);
        };
        load();
    }, [fetchSummary, fetchRecords]);

    const handleRefresh = async () => {
        setRefreshing(true);
        await Promise.all([fetchSummary(), fetchRecords()]);
        setRefreshing(false);
    };


    // --------------------------------------------------------
    // DERIVED
    // --------------------------------------------------------

    const filtered = useMemo(() =>
        levelFilter === "ALL"
            ? records
            : records.filter(r => (r.risk_level || "").toUpperCase() === levelFilter),
        [records, levelFilter]
    );

    const distPct = (count) => {
        const total = summary?.total_assessed || 0;
        return total > 0 ? Math.round((count / total) * 100) : 0;
    };

    const overallLevel = (summary?.overall_risk_level || "LOW").toUpperCase();
    const overallMeta  = levelOf(overallLevel);
    const dist         = summary?.distribution || { LOW: 0, MEDIUM: 0, HIGH: 0, EXTREME: 0 };

    // Count how many records have each signal in danger/caution
    const signalAlerts = useMemo(() => {
        return SIGNAL_META.map(sig => {
            const danger  = records.filter(r => getSignalStatus(r[sig.key], sig.safe, sig.warn) === "danger").length;
            const caution = records.filter(r => getSignalStatus(r[sig.key], sig.safe, sig.warn) === "caution").length;
            return { ...sig, danger, caution };
        });
    }, [records]);

    const dangerZones = useMemo(() =>
        records
            .filter(r => ["HIGH", "EXTREME"].includes((r.risk_level || "").toUpperCase()))
            .slice(0, 6),
        [records]
    );

    // What to do next — driven by the overall level
    const ACTION_ADVICE = {
        LOW:     { text: "Conditions are safe. Proceed with standard precautions and check again before departure.",     cta: "View full location data below" },
        MEDIUM:  { text: "Some areas are elevated. Review the signal cards and danger zones before planning your route.", cta: "Filter high-risk locations below" },
        HIGH:    { text: "Hazardous conditions detected. Postpone non-essential operations and monitor updates.",          cta: "See which signals are driving risk" },
        EXTREME: { text: "Dangerous conditions across multiple locations. All marine operations should be suspended.",    cta: "Check danger zones before any movement" },
    };
    const actionAdvice = ACTION_ADVICE[overallLevel] || ACTION_ADVICE.LOW;


    // --------------------------------------------------------
    // RENDER
    // --------------------------------------------------------

    return (
        <div className="risk-page">

            {/* ================================================
                HEADER
            ================================================ */}

            <div className="risk-header">

                <div>
                    <div className="page-eyebrow">OCEAN INTELLIGENCE</div>
                    <h1>Risk Analysis</h1>
                    <p>
                        Know before you go. Real-time ocean safety assessment
                        across wave height, wind speed, sea temperature, and
                        current conditions — so you can make informed decisions
                        before entering the water.
                    </p>
                </div>

                <div className="risk-header-actions">
                    <div className="live-data-badge">
                        <span className="live-dot"></span>
                        Live Data
                    </div>
                    <button
                        className="refresh-btn"
                        onClick={handleRefresh}
                        disabled={refreshing}
                    >
                        <RefreshCw size={16} className={refreshing ? "spin" : ""} />
                        {refreshing ? "Refreshing..." : "Refresh"}
                    </button>
                </div>

            </div>


            {/* ================================================
                OVERALL SAFETY STATUS — the most important thing
                a marine user needs to see first
            ================================================ */}

            {summary && (
                <div className={`risk-status-banner ${overallMeta.bannerClass}`}>

                    <div className="risk-status-icon">
                        {overallMeta.icon}
                    </div>

                    <div className="risk-status-body">
                        <strong>Current Ocean Safety Status: {overallMeta.label}</strong>
                        <span>{overallMeta.advice}</span>
                    </div>

                    <div className="risk-status-score">
                        <strong>{summary.average_risk_score ?? "--"}<span>/100</span></strong>
                        <span>Average Risk Score</span>
                    </div>

                </div>
            )}


            {/* ================================================
                WHAT TO DO NOW — action advice tied to current level
            ================================================ */}

            {summary && (
                <div className="risk-action-card">
                    <div className="risk-action-left">
                        <strong>What this means for you</strong>
                        <p>{actionAdvice.text}</p>
                    </div>
                    <div className="risk-action-right">
                        <span>{actionAdvice.cta} ↓</span>
                    </div>
                </div>
            )}


            {/* ================================================
                HOW THIS PAGE WORKS — collapsible, out of the way
            ================================================ */}

            <details className="risk-explainer-card">
                <summary>
                    <div className="risk-explainer-icon"><Info size={16} /></div>
                    <span>How risk scores are calculated</span>
                </summary>
                <p>
                    Each ocean location is scored 0–100 by combining four signals:
                    <strong> wave height</strong>, <strong>wind speed</strong>,
                    <strong> sea temperature shift</strong>, and <strong>current speed</strong>.
                    Validated anomaly detections from the AI models add additional weight.
                    A score above 50 means conditions are hazardous for most marine operations.
                    Scores above 75 are extreme — operations should stop.
                </p>
            </details>


            {/* ================================================
                SIGNAL BREAKDOWN — what's actually driving risk
            ================================================ */}

            <div className="risk-signals-section">

                <div className="risk-section-title">
                    <ShieldAlert size={16} />
                    <span>What's driving risk right now</span>
                </div>

                <div className="risk-signals-grid">

                    {signalAlerts.map(sig => (
                        <div
                            key={sig.key}
                            className={`risk-signal-card ${sig.danger > 0 ? "signal-danger" : sig.caution > 0 ? "signal-caution" : "signal-safe"}`}
                        >
                            <div className="risk-signal-top">
                                <div className="risk-signal-icon">{sig.icon}</div>
                                <span className="risk-signal-label">{sig.plainName}</span>
                                {sig.danger > 0 ? (
                                    <span className="signal-status-pill pill-danger">Dangerous</span>
                                ) : sig.caution > 0 ? (
                                    <span className="signal-status-pill pill-caution">Elevated</span>
                                ) : (
                                    <span className="signal-status-pill pill-safe">Clear</span>
                                )}
                            </div>

                            <div className="risk-signal-meaning">
                                {sig.whatItMeans}
                            </div>

                            <div className="risk-signal-counts">
                                {sig.danger > 0 ? (
                                    <span className="signal-count-danger">
                                        {sig.danger} location{sig.danger !== 1 ? "s" : ""} above safe limit
                                    </span>
                                ) : sig.caution > 0 ? (
                                    <span className="signal-count-caution">
                                        {sig.caution} location{sig.caution !== 1 ? "s" : ""} approaching limit
                                    </span>
                                ) : (
                                    <span className="signal-count-safe">
                                        <CheckCircle size={13} /> All locations within safe range
                                    </span>
                                )}
                            </div>

                            {(sig.danger > 0 || sig.caution > 0) && (
                                <div className="risk-signal-action">
                                    → {sig.action}
                                </div>
                            )}

                        </div>
                    ))}

                </div>

            </div>


            {/* ================================================
                DANGER ZONES — top high/extreme locations
            ================================================ */}

            {dangerZones.length > 0 && (
                <div className="risk-danger-zones">

                    <div className="risk-section-title">
                        <Flame size={16} />
                        <span>Danger zones — avoid or proceed with extreme caution</span>
                    </div>

                    <div className="risk-zones-grid">

                        {dangerZones.map((row, idx) => {
                            const meta = levelOf(row.risk_level);
                            const lat  = row.latitude  != null ? Number(row.latitude)  : null;
                            const lon  = row.longitude != null ? Number(row.longitude) : null;
                            const latDir = lat != null ? (lat >= 0 ? "N" : "S") : "";
                            const lonDir = lon != null ? (lon >= 0 ? "E" : "W") : "";
                            const activeSignals = SIGNAL_META.filter(sig => {
                                const status = getSignalStatus(row[sig.key], sig.safe, sig.warn);
                                return status !== "safe" && row[sig.key] != null;
                            });
                            return (
                                <div key={idx} className={`risk-zone-card zone-${(row.risk_level || "low").toLowerCase()}`}>

                                    <div className="risk-zone-header">
                                        <div className="risk-zone-loc">
                                            <MapPin size={14} />
                                            <div>
                                                <span className="zone-coords">
                                                    {lat != null ? `${Math.abs(lat).toFixed(2)}° ${latDir}` : "--"}
                                                    {" · "}
                                                    {lon != null ? `${Math.abs(lon).toFixed(2)}° ${lonDir}` : "--"}
                                                </span>
                                            </div>
                                        </div>
                                        <span className={`risk-badge ${meta.badgeClass}`}>
                                            {row.risk_level || "LOW"}
                                        </span>
                                    </div>

                                    <div className="risk-zone-score-row">
                                        <div className="risk-zone-score">
                                            <div
                                                className="risk-zone-bar"
                                                style={{ width: `${row.risk_score ?? 0}%` }}
                                            />
                                        </div>
                                        <span className="zone-score-val">{row.risk_score != null ? Number(row.risk_score).toFixed(0) : "--"}/100</span>
                                    </div>

                                    {activeSignals.length > 0 && (
                                        <div className="risk-zone-why">
                                            <span className="zone-why-label">Why it's flagged:</span>
                                            <div className="risk-zone-signals">
                                                {activeSignals.map(sig => {
                                                    const status = getSignalStatus(row[sig.key], sig.safe, sig.warn);
                                                    return (
                                                        <span key={sig.key} className={`zone-signal-tag tag-${status}`}>
                                                            {sig.icon}
                                                            {sig.plainName} {Number(row[sig.key]).toFixed(1)}{sig.unit}
                                                        </span>
                                                    );
                                                })}
                                            </div>
                                        </div>
                                    )}

                                    <div className="risk-zone-time">
                                        <Clock size={12} />
                                        <span>{formatDate(row.time)}</span>
                                    </div>

                                </div>
                            );
                        })}

                    </div>

                </div>
            )}


            {/* ================================================
                DISTRIBUTION — how widespread is the risk
            ================================================ */}

            {summary && (
                <div className="risk-distribution-card">

                    <div className="risk-distribution-header">
                        <div>
                            <h2>How widespread is the risk?</h2>
                            <p>
                                Out of {summary.total_assessed?.toLocaleString()} assessed ocean
                                locations, here's how conditions are distributed.
                            </p>
                        </div>
                    </div>

                    <div className="risk-distribution-body">
                        {LEVEL_ORDER.map((lvl) => {
                            const meta = levelOf(lvl);
                            const pct  = distPct(dist[lvl] ?? 0);
                            return (
                                <div className="risk-dist-row" key={lvl}>
                                    <span className={`risk-dist-label ${meta.labelClass}`}>
                                        {lvl}
                                    </span>
                                    <div className="risk-dist-bar-track">
                                        <div
                                            className={`risk-dist-bar-fill ${meta.fillClass}`}
                                            style={{ width: `${pct}%` }}
                                        />
                                    </div>
                                    <span className="risk-dist-pct">{pct}%</span>
                                    <span className="risk-dist-count">
                                        {(dist[lvl] ?? 0).toLocaleString()}
                                    </span>
                                </div>
                            );
                        })}
                    </div>

                </div>
            )}


            {/* ================================================
                ERROR
            ================================================ */}

            {error && (
                <div className="risk-error">
                    <AlertTriangle size={20} />
                    <div>
                        <strong>Unable to load risk data</strong>
                        <p>{error}</p>
                    </div>
                </div>
            )}


            {/* ================================================
                FULL RECORDS TABLE
            ================================================ */}

            <div className="risk-data-card">

                <div className="risk-data-header">
                    <div>
                        <h2>All Assessed Locations</h2>
                        <p>
                            Full breakdown of every scored ocean observation.
                            Filter by risk level to focus on areas of concern.
                        </p>
                    </div>
                    <span className="record-count">
                        {loading ? "Loading..." : `${filtered.length} records`}
                    </span>
                </div>

                <div className="risk-filters">
                    <select
                        className="risk-select"
                        value={levelFilter}
                        onChange={(e) => setLevelFilter(e.target.value)}
                    >
                        <option value="ALL">All risk levels</option>
                        <option value="LOW">Low — safe conditions</option>
                        <option value="MEDIUM">Medium — exercise caution</option>
                        <option value="HIGH">High — hazardous</option>
                        <option value="EXTREME">Extreme — do not operate</option>
                    </select>
                </div>

                <div className="risk-table-wrapper">

                    {loading ? (

                        <div className="risk-loading">
                            <RefreshCw size={24} className="spin" />
                            <span>Loading risk data...</span>
                        </div>

                    ) : filtered.length === 0 ? (

                        <div className="risk-empty">
                            <ShieldCheck size={32} />
                            <h3>No records match this filter</h3>
                            <p>Try selecting a different risk level.</p>
                        </div>

                    ) : (

                        <table className="risk-table">

                            <thead>
                                <tr>
                                    <th>Time</th>
                                    <th>Location</th>
                                    <th>Safety Status</th>
                                    <th>Risk Score</th>
                                    <th>
                                        <span className="th-with-icon"><Waves size={13} /> Wave Height</span>
                                    </th>
                                    <th>
                                        <span className="th-with-icon"><Wind size={13} /> Wind Speed</span>
                                    </th>
                                    <th>
                                        <span className="th-with-icon"><Thermometer size={13} /> SST Anomaly</span>
                                    </th>
                                    <th>
                                        <span className="th-with-icon"><Navigation size={13} /> Current</span>
                                    </th>
                                </tr>
                            </thead>

                            <tbody>
                                {filtered.map((row, idx) => {
                                    const meta = levelOf(row.risk_level);
                                    return (
                                        <tr key={idx}>

                                            <td>
                                                <div className="time-cell">
                                                    <Clock size={15} />
                                                    <span>{formatDate(row.time)}</span>
                                                </div>
                                            </td>

                                            <td>
                                                <div className="location-cell">
                                                    <MapPin size={15} />
                                                    <div>
                                                        <strong>
                                                            {row.latitude != null ? Number(row.latitude).toFixed(4) + "°" : "--"}
                                                        </strong>
                                                        <span>
                                                            {row.longitude != null ? Number(row.longitude).toFixed(4) + "°" : "--"}
                                                        </span>
                                                    </div>
                                                </div>
                                            </td>

                                            <td>
                                                <span className={`risk-badge ${meta.badgeClass}`}>
                                                    {row.risk_level || "LOW"}
                                                </span>
                                            </td>

                                            <td>
                                                <div className="score-cell">
                                                    <div className="score-bar-track">
                                                        <div
                                                            className={`score-bar-fill ${meta.scoreClass}`}
                                                            style={{ width: `${row.risk_score ?? 0}%` }}
                                                        />
                                                    </div>
                                                    <span className="score-value">
                                                        {row.risk_score != null ? Number(row.risk_score).toFixed(1) : "--"}
                                                    </span>
                                                </div>
                                            </td>

                                            {SIGNAL_META.map(sig => {
                                                const status = getSignalStatus(row[sig.key], sig.safe, sig.warn);
                                                return (
                                                    <td key={sig.key} className={`signal-cell signal-cell-${status}`}>
                                                        {row[sig.key] != null
                                                            ? `${Number(row[sig.key]).toFixed(2)} ${sig.unit}`
                                                            : "--"}
                                                    </td>
                                                );
                                            })}

                                        </tr>
                                    );
                                })}
                            </tbody>

                        </table>

                    )}

                </div>

            </div>

        </div>
    );
};

export default RiskAnalysis;
