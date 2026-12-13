import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
    LayoutDashboard,
    ShieldAlert,
    ShieldCheck,
    AlertTriangle,
    Flame,
    RefreshCw,
    MapPin,
    Clock,
    Activity,
    TrendingUp,
} from "lucide-react";

import { getRiskSummary, getRiskAssessment } from "../../services/riskService";
import api from "../../services/api";
import "./authority-dashboard.css";


// ============================================================
// CONSTANTS
// ============================================================

const LEVEL_META = {
    LOW: {
        label:       "All Clear",
        advice:      "Ocean conditions are within safe parameters. Standard monitoring protocols apply.",
        icon:        <ShieldCheck size={22} />,
        bannerClass: "auth-banner-low",
    },
    MEDIUM: {
        label:       "Elevated Conditions",
        advice:      "Some areas show elevated readings. Increase monitoring frequency and alert coastal stations.",
        icon:        <AlertTriangle size={22} />,
        bannerClass: "auth-banner-medium",
    },
    HIGH: {
        label:       "Hazardous Conditions",
        advice:      "Hazardous conditions detected across multiple zones. Consider issuing public advisories.",
        icon:        <ShieldAlert size={22} />,
        bannerClass: "auth-banner-high",
    },
    EXTREME: {
        label:       "Critical Alert",
        advice:      "Extreme conditions active. Initiate emergency protocols and restrict marine access immediately.",
        icon:        <Flame size={22} />,
        bannerClass: "auth-banner-extreme",
    },
};

const LEVEL_ORDER = ["LOW", "MEDIUM", "HIGH", "EXTREME"];

const DIST_LABEL_CLASS = {
    LOW:     "dist-label-low",
    MEDIUM:  "dist-label-medium",
    HIGH:    "dist-label-high",
    EXTREME: "dist-label-extreme",
};

const DIST_FILL_CLASS = {
    LOW:     "dist-fill-low",
    MEDIUM:  "dist-fill-medium",
    HIGH:    "dist-fill-high",
    EXTREME: "dist-fill-extreme",
};

const RISK_BADGE_CLASS = {
    LOW:     "auth-risk-low",
    MEDIUM:  "auth-risk-medium",
    HIGH:    "auth-risk-high",
    EXTREME: "auth-risk-extreme",
};

const SEV_BADGE_CLASS = {
    EXTREME: "sev-extreme",
    HIGH:    "sev-high",
    MEDIUM:  "sev-medium",
    NORMAL:  "sev-normal",
};

const DOT_CLASS = {
    EXTREME: "dot-extreme",
    HIGH:    "dot-high",
    MEDIUM:  "dot-medium",
    NORMAL:  "dot-normal",
};


// ============================================================
// HELPERS
// ============================================================

const formatDate = (value) => {
    if (!value) return "--";
    const d = new Date(value);
    return isNaN(d.getTime())
        ? value
        : d.toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
};

const fmtCoord = (lat, lon) => {
    if (lat == null || lon == null) return "--";
    const la = Math.abs(Number(lat)).toFixed(2);
    const lo = Math.abs(Number(lon)).toFixed(2);
    const ld = Number(lat)  >= 0 ? "N" : "S";
    const lod = Number(lon) >= 0 ? "E" : "W";
    return `${la}° ${ld} · ${lo}° ${lod}`;
};

const levelOf = (level) =>
    LEVEL_META[(level || "LOW").toUpperCase()] || LEVEL_META.LOW;


// ============================================================
// COMPONENT
// ============================================================

const MarineAuthorityDashboard = () => {

    const [summary,    setSummary]    = useState(null);
    const [records,    setRecords]    = useState([]);
    const [anomalies,  setAnomalies]  = useState([]);
    const [loading,    setLoading]    = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [error,      setError]      = useState("");


    // --------------------------------------------------------
    // FETCH
    // --------------------------------------------------------

    const fetchRiskSummary = useCallback(async () => {
        try {
            const res = await getRiskSummary(2000);
            if (res.data?.success) setSummary(res.data);
        } catch (err) {
            console.error("Risk summary error:", err);
        }
    }, []);

    const fetchRiskRecords = useCallback(async () => {
        try {
            const res = await getRiskAssessment({ limit: 500 });
            if (res.data?.success)
                setRecords(Array.isArray(res.data.data) ? res.data.data : []);
        } catch (err) {
            console.error("Risk records error:", err);
        }
    }, []);

    const fetchAnomalies = useCallback(async () => {
        try {
            const res = await api.get("/api/anomalies/", { params: { limit: 100 } });
            if (res.data?.success)
                setAnomalies(Array.isArray(res.data.anomalies) ? res.data.anomalies : []);
        } catch (err) {
            console.error("Anomalies error:", err);
        }
    }, []);

    const loadAll = useCallback(async () => {
        setError("");
        try {
            await Promise.all([
                fetchRiskSummary(),
                fetchRiskRecords(),
                fetchAnomalies(),
            ]);
        } catch (err) {
            setError("Failed to load dashboard data. Please refresh.");
        }
    }, [fetchRiskSummary, fetchRiskRecords, fetchAnomalies]);

    useEffect(() => {
        const init = async () => {
            setLoading(true);
            await loadAll();
            setLoading(false);
        };
        init();
    }, [loadAll]);

    const handleRefresh = async () => {
        setRefreshing(true);
        await loadAll();
        setRefreshing(false);
    };


    // --------------------------------------------------------
    // DERIVED STATE
    // --------------------------------------------------------

    const overallLevel = (summary?.overall_risk_level || "LOW").toUpperCase();
    const overallMeta  = levelOf(overallLevel);
    const dist         = summary?.distribution || { LOW: 0, MEDIUM: 0, HIGH: 0, EXTREME: 0 };
    const total        = summary?.total_assessed || 0;

    const distPct = (count) =>
        total > 0 ? Math.round((count / total) * 100) : 0;

    const dangerZones = useMemo(() =>
        records
            .filter(r => ["HIGH", "EXTREME"].includes((r.risk_level || "").toUpperCase()))
            .slice(0, 6),
        [records]
    );

    const recentAnomalies = useMemo(() =>
        anomalies
            .filter(a => a.validated_anomaly_severity &&
                         a.validated_anomaly_severity !== "NORMAL")
            .slice(0, 6),
        [anomalies]
    );

    const extremeCount = dist.EXTREME || 0;
    const highCount    = dist.HIGH    || 0;
    const avgScore     = summary?.average_risk_score ?? "--";

    const anomalyExtremeCount = useMemo(() =>
        anomalies.filter(a =>
            (a.validated_anomaly_severity || "").toUpperCase() === "EXTREME"
        ).length,
        [anomalies]
    );

    // Stat card badge logic
    const riskBadge = extremeCount > 0
        ? { cls: "badge-danger",  label: "Critical" }
        : highCount > 0
            ? { cls: "badge-warning", label: "Elevated" }
            : { cls: "badge-safe",    label: "Normal" };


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
                    <h1>Situation Overview</h1>
                    <p>
                        Real-time ocean risk status, danger zone monitoring,
                        and anomaly intelligence for maritime decision-making.
                    </p>
                </div>

                <div className="authority-header-actions">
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
                ERROR
            ================================================ */}

            {error && (
                <div className="authority-error">
                    <AlertTriangle size={18} />
                    <div>
                        <strong>Dashboard Error</strong>
                        {error}
                    </div>
                </div>
            )}


            {/* ================================================
                OVERALL STATUS BANNER
            ================================================ */}

            {summary && (
                <div className={`authority-status-banner ${overallMeta.bannerClass}`}>

                    <div className="authority-status-icon">
                        {overallMeta.icon}
                    </div>

                    <div className="authority-status-body">
                        <strong>Fleet Status: {overallMeta.label}</strong>
                        <span>{overallMeta.advice}</span>
                    </div>

                    <div className="authority-status-meta">
                        <div className="authority-status-stat">
                            <strong>
                                {avgScore}
                                <span>/100</span>
                            </strong>
                            <span>Avg Risk Score</span>
                        </div>
                        <div className="authority-status-stat">
                            <strong>{total.toLocaleString()}</strong>
                            <span>Zones Assessed</span>
                        </div>
                    </div>

                </div>
            )}


            {/* ================================================
                STAT CARDS
            ================================================ */}

            <div className="authority-stats-grid">

                {/* EXTREME ZONES */}
                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-red">
                            <Flame size={20} />
                        </div>
                        <span className={`stat-card-badge ${extremeCount > 0 ? "badge-danger" : "badge-safe"}`}>
                            {extremeCount > 0 ? "Active" : "Clear"}
                        </span>
                    </div>
                    <div className="stat-card-value">
                        {loading ? "--" : extremeCount.toLocaleString()}
                    </div>
                    <div className="stat-card-label">Extreme Risk Zones</div>
                    <div className="stat-card-sub">Require immediate attention</div>
                </div>

                {/* HIGH RISK ZONES */}
                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-orange">
                            <ShieldAlert size={20} />
                        </div>
                        <span className={`stat-card-badge ${highCount > 0 ? "badge-warning" : "badge-safe"}`}>
                            {highCount > 0 ? "Elevated" : "Normal"}
                        </span>
                    </div>
                    <div className="stat-card-value">
                        {loading ? "--" : highCount.toLocaleString()}
                    </div>
                    <div className="stat-card-label">High Risk Zones</div>
                    <div className="stat-card-sub">Hazardous conditions present</div>
                </div>

                {/* ANOMALIES */}
                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-purple">
                            <Activity size={20} />
                        </div>
                        <span className={`stat-card-badge ${anomalyExtremeCount > 0 ? "badge-danger" : "badge-info"}`}>
                            {anomalyExtremeCount > 0 ? "Critical" : "Monitored"}
                        </span>
                    </div>
                    <div className="stat-card-value">
                        {loading ? "--" : anomalies.length.toLocaleString()}
                    </div>
                    <div className="stat-card-label">Anomalies Detected</div>
                    <div className="stat-card-sub">{anomalyExtremeCount} extreme severity</div>
                </div>

                {/* AVG RISK SCORE */}
                <div className="authority-stat-card">
                    <div className="stat-card-top">
                        <div className="stat-card-icon stat-icon-teal">
                            <TrendingUp size={20} />
                        </div>
                        <span className={`stat-card-badge ${riskBadge.cls}`}>
                            {riskBadge.label}
                        </span>
                    </div>
                    <div className="stat-card-value">
                        {loading ? "--" : avgScore}
                    </div>
                    <div className="stat-card-label">Average Risk Score</div>
                    <div className="stat-card-sub">Across {total.toLocaleString()} locations</div>
                </div>

            </div>


            {/* ================================================
                MAIN GRID — distribution + danger zones
            ================================================ */}

            <div className="authority-main-grid">


                {/* RISK DISTRIBUTION */}

                <div className="authority-panel">

                    <div className="authority-panel-header">
                        <div className="authority-panel-title">
                            <LayoutDashboard size={16} />
                            Risk Level Distribution
                        </div>
                        <span className="authority-panel-count">
                            {total.toLocaleString()} zones
                        </span>
                    </div>

                    {loading ? (
                        <div className="authority-loading">
                            <RefreshCw size={20} className="spin" />
                        </div>
                    ) : (
                        <div className="authority-dist-body">
                            {LEVEL_ORDER.map(lvl => {
                                const pct = distPct(dist[lvl] ?? 0);
                                return (
                                    <div className="authority-dist-row" key={lvl}>
                                        <span className={`authority-dist-label ${DIST_LABEL_CLASS[lvl]}`}>
                                            {lvl}
                                        </span>
                                        <div className="authority-dist-track">
                                            <div
                                                className={`authority-dist-fill ${DIST_FILL_CLASS[lvl]}`}
                                                style={{ width: `${pct}%` }}
                                            />
                                        </div>
                                        <span className="authority-dist-pct">{pct}%</span>
                                        <span className="authority-dist-count">
                                            {(dist[lvl] ?? 0).toLocaleString()}
                                        </span>
                                    </div>
                                );
                            })}
                        </div>
                    )}

                </div>


                {/* DANGER ZONES */}

                <div className="authority-panel">

                    <div className="authority-panel-header">
                        <div className="authority-panel-title">
                            <Flame size={16} />
                            Top Danger Zones
                        </div>
                        <span className="authority-panel-count">
                            {dangerZones.length} zones
                        </span>
                    </div>

                    {loading ? (
                        <div className="authority-loading">
                            <RefreshCw size={20} className="spin" />
                        </div>
                    ) : dangerZones.length === 0 ? (
                        <div className="authority-empty">
                            <ShieldCheck size={28} />
                            <span>No high-risk zones detected</span>
                        </div>
                    ) : (
                        <div className="authority-zones-list">
                            {dangerZones.map((row, idx) => {
                                const lvl = (row.risk_level || "LOW").toUpperCase();
                                return (
                                    <div className="authority-zone-row" key={idx}>

                                        <div className={`zone-row-rank ${lvl === "EXTREME" ? "rank-extreme" : "rank-high"}`}>
                                            {idx + 1}
                                        </div>

                                        <div className="zone-row-loc">
                                            <span className="zone-row-coords">
                                                <MapPin size={11} style={{ display: "inline", marginRight: 3, color: "#37aeb1" }} />
                                                {fmtCoord(row.latitude, row.longitude)}
                                            </span>
                                            <span className="zone-row-time">
                                                <Clock size={10} style={{ display: "inline", marginRight: 3 }} />
                                                {formatDate(row.time)}
                                            </span>
                                        </div>

                                        <div className="zone-row-score">
                                            <span className="zone-score-num">
                                                {row.risk_score != null ? Number(row.risk_score).toFixed(0) : "--"}
                                            </span>
                                            <div className="zone-score-bar-track">
                                                <div
                                                    className="zone-score-bar-fill"
                                                    style={{ width: `${row.risk_score ?? 0}%` }}
                                                />
                                            </div>
                                        </div>

                                        <span className={`auth-risk-badge ${RISK_BADGE_CLASS[lvl] || "auth-risk-low"}`}>
                                            {lvl}
                                        </span>

                                    </div>
                                );
                            })}
                        </div>
                    )}

                </div>

            </div>


            {/* ================================================
                RECENT ANOMALIES FEED
            ================================================ */}

            <div className="authority-full-panel">

                <div className="authority-panel-header">
                    <div className="authority-panel-title">
                        <AlertTriangle size={16} />
                        Recent Anomaly Detections
                    </div>
                    <span className="authority-panel-count">
                        {recentAnomalies.length} flagged
                    </span>
                </div>

                {loading ? (
                    <div className="authority-loading">
                        <RefreshCw size={20} className="spin" />
                        <span>Loading anomaly data...</span>
                    </div>
                ) : recentAnomalies.length === 0 ? (
                    <div className="authority-empty">
                        <ShieldCheck size={28} />
                        <span>No significant anomalies detected</span>
                    </div>
                ) : (
                    <div className="authority-anomaly-list">
                        {recentAnomalies.map((a, idx) => {
                            const sev = (a.validated_anomaly_severity || "NORMAL").toUpperCase();
                            return (
                                <div className="authority-anomaly-row" key={idx}>

                                    <div className={`anomaly-row-dot ${DOT_CLASS[sev] || "dot-normal"}`} />

                                    <div className="anomaly-row-body">
                                        <span className="anomaly-row-type">
                                            {a.validated_anomaly_type || "Unknown Anomaly"}
                                        </span>
                                        <span className="anomaly-row-loc">
                                            <MapPin size={10} />
                                            {fmtCoord(a.latitude, a.longitude)}
                                        </span>
                                    </div>

                                    <div className="anomaly-row-meta">
                                        <span className="anomaly-row-time">
                                            {formatDate(a.time)}
                                        </span>
                                        <span className={`severity-badge-sm ${SEV_BADGE_CLASS[sev] || "sev-normal"}`}>
                                            {sev}
                                        </span>
                                    </div>

                                </div>
                            );
                        })}
                    </div>
                )}

            </div>


        </div>
    );
};

export default MarineAuthorityDashboard;
