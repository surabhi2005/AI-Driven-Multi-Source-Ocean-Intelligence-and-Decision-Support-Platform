import React, {
    useEffect,
    useState,
    useCallback
} from "react";

import {
    Link,
    useNavigate
} from "react-router-dom";

import {
    ArrowUpRight,
    Map,
    RefreshCw,
    Activity,
    UserRound,
    AlertTriangle,
    Clock,
    MapPin
} from "lucide-react";

import StatCard from "../../components/dashboard/StatCard";
import SectionHeader from "../../components/dashboard/SectionHeader";
import OceanTrendChart from "../../components/dashboard/OceanTrendChart";
import AnomalyDistribution from "../../components/dashboard/AnomalyDistribution";
import DataQualityCard from "../../components/dashboard/DataQualityCard";

import "./dashboard.css";


/* =========================================================
   API CONFIGURATION
   ========================================================= */

const API_BASE = "http://localhost:5000";


/* =========================================================
   DEFAULT DASHBOARD STATE
   ========================================================= */

const DEFAULT_DASHBOARD_DATA = {
    total_observations: 0,
    data_sources: 0,
    total_anomalies: 0,
    high_severity: 0,
    extreme: 0,
    data_completeness: 0,
    anomaly_percentage: 0,
    updated_at: null,
    latest_sst: null,

    severity: {
        medium: 0,
        high: 0,
        extreme: 0
    }
};


/* =========================================================
   MARINE USER DASHBOARD
   ========================================================= */

const MarineUserDashboard = () => {

    const navigate = useNavigate();


    /* =====================================================
       USER STATE
       ===================================================== */

    const [user, setUser] = useState(null);


    /* =====================================================
       DASHBOARD STATE
       ===================================================== */

    const [dashboardData, setDashboardData] = useState(
        DEFAULT_DASHBOARD_DATA
    );


    /* =====================================================
       UI STATE
       ===================================================== */

    const [loading, setLoading] = useState(true);

    const [error, setError] = useState("");

    const [lastUpdated, setLastUpdated] = useState(null);

    const [activeAlerts, setActiveAlerts] = useState([]);


    /* =====================================================
       LOAD USER
       ===================================================== */

    const loadUser = useCallback(() => {

        try {

            const storedUser = localStorage.getItem("user");

            if (!storedUser) {
                setUser(null);
                return;
            }

            const parsedUser = JSON.parse(storedUser);

            setUser(parsedUser);

        } catch (error) {

            console.error(
                "Failed to read stored user:",
                error
            );

            setUser(null);
        }

    }, []);


    /* =====================================================
       GET AUTH TOKEN
       ===================================================== */

    const getToken = () => {

        return (
            localStorage.getItem("access_token") ||
            localStorage.getItem("accessToken") ||
            localStorage.getItem("token") ||
            localStorage.getItem("jwt")
        );

    };


    /* =====================================================
       LOAD DASHBOARD DATA
       ===================================================== */

    const loadDashboard = useCallback(
        async () => {

            const token = getToken();


            /* ---------------------------------------------
               TOKEN CHECK
               --------------------------------------------- */

            if (!token) {

                setError(
                    "Authentication token not found. Please login again."
                );

                setLoading(false);

                return;
            }


            try {

                setLoading(true);

                setError("");


                /* -----------------------------------------
                   API REQUEST
                   ----------------------------------------- */

                const response = await fetch(
                    `${API_BASE}/api/dashboard/marine-summary`,
                    {
                        method: "GET",

                        headers: {
                            Authorization: `Bearer ${token}`,
                            Accept: "application/json"
                        }
                    }
                );


                /* -----------------------------------------
                   AUTHENTICATION ERROR
                   ----------------------------------------- */

                if (response.status === 401) {

                    setError(
                        "Your session has expired. Please login again."
                    );

                    setLoading(false);

                    return;
                }


                /* -----------------------------------------
                   NOT FOUND
                   ----------------------------------------- */

                if (response.status === 404) {

                    throw new Error(
                        "Dashboard API endpoint was not found. Check Flask route /api/dashboard/marine-summary."
                    );
                }


                /* -----------------------------------------
                   OTHER SERVER ERRORS
                   ----------------------------------------- */

                if (!response.ok) {

                    throw new Error(
                        `Dashboard request failed with status ${response.status}`
                    );
                }


                /* -----------------------------------------
                   PARSE RESPONSE
                   ----------------------------------------- */

                const result = await response.json();


                if (!result.success) {

                    throw new Error(
                        result.message ||
                        "Unable to load dashboard data."
                    );
                }


                /* -----------------------------------------
                   HANDLE DATA
                   ----------------------------------------- */

                const data = result.data || {};


                const medium =
                    Number(
                        data.severity?.medium ??
                        data.medium ??
                        0
                    );


                const high =
                    Number(
                        data.severity?.high ??
                        data.high_severity ??
                        data.high ??
                        0
                    );


                const extreme =
                    Number(
                        data.severity?.extreme ??
                        data.extreme ??
                        0
                    );


                const totalAnomalies =
                    Number(
                        data.total_anomalies ??
                        data.anomalies ??
                        0
                    );


                const completeness =
                    Number(
                        data.data_completeness ??
                        data.completeness ??
                        0
                    );


                /* -----------------------------------------
                   UPDATE DASHBOARD
                   ----------------------------------------- */

                setDashboardData({

                    total_observations:
                        Number(
                            data.total_observations ?? 0
                        ),

                    data_sources:
                        Number(
                            data.data_sources ?? 0
                        ),

                    total_anomalies:
                        totalAnomalies,

                    high_severity:
                        high,

                    extreme:
                        extreme,

                    data_completeness:
                        completeness,

                    anomaly_percentage:
                        Number(
                            data.anomaly_percentage ?? 0
                        ),

                    updated_at:
                        data.updated_at ?? null,

                    latest_sst:
                        data.latest_sst ?? null,

                    severity: {
                        medium,
                        high,
                        extreme
                    }

                });


                /* -----------------------------------------
                   UPDATED TIME
                   ----------------------------------------- */

                setLastUpdated(
                    data.updated_at ||
                    new Date().toISOString()
                );

            } catch (error) {

                console.error(
                    "Marine dashboard error:",
                    error
                );

                setError(
                    error.message ||
                    "Failed to fetch dashboard data."
                );

            } finally {

                setLoading(false);

            }

        },
        []
    );

    const loadActiveAlerts = useCallback(async () => {
        const token = getToken();

        if (!token) return;

        try {
            const response = await fetch(
                `${API_BASE}/api/authority/active-alerts?limit=10`,
                {
                    method: "GET",
                    headers: {
                        Authorization: `Bearer ${token}`,
                        Accept: "application/json"
                    }
                }
            );

            if (!response.ok) return;

            const result = await response.json();
            if (result.success) {
                setActiveAlerts(
                    Array.isArray(result.alerts) ? result.alerts : []
                );
            }
        } catch (error) {
            console.error("Active alerts error:", error);
        }
    }, []);


    /* =====================================================
       INITIAL LOAD
       ===================================================== */

    useEffect(() => {

        loadUser();

        loadDashboard();

        loadActiveAlerts();

    }, [
        loadUser,
        loadDashboard,
        loadActiveAlerts
    ]);


    /* =====================================================
       REFRESH
       ===================================================== */

    const handleRefresh = () => {

        loadDashboard();

        loadActiveAlerts();

    };


    /* =====================================================
       GREETING
       ===================================================== */

    const getGreeting = () => {

        const hour = new Date().getHours();

        if (hour < 12) {
            return "Good morning";
        }

        if (hour < 17) {
            return "Good afternoon";
        }

        return "Good evening";

    };


    /* =====================================================
       USER NAME
       ===================================================== */

    const fullName =
        user?.full_name ||
        user?.name ||
        user?.username ||
        "Explorer";


    const firstName =
        String(fullName)
            .trim()
            .split(/\s+/)[0] ||
        "Explorer";


    /* =====================================================
       USER INITIAL
       ===================================================== */

    const userInitial =
        firstName
            .charAt(0)
            .toUpperCase() ||
        "U";


    /* =====================================================
       FORMAT UPDATED TIME
       ===================================================== */

    const formatUpdatedTime = () => {

        if (!lastUpdated) {

            return "Updated just now";

        }


        const date = new Date(lastUpdated);


        if (Number.isNaN(date.getTime())) {

            return "Updated just now";

        }


        return `Updated ${date.toLocaleString(
            "en-IN",
            {
                day: "2-digit",
                month: "short",
                year: "numeric",
                hour: "2-digit",
                minute: "2-digit"
            }
        )}`;

    };


    /* =====================================================
       CALCULATED SEVERITY PERCENTAGES
       ===================================================== */

    const totalAnomalies =
        dashboardData.total_anomalies;


    const mediumPercentage =
        totalAnomalies > 0
            ? (
                dashboardData.severity.medium /
                totalAnomalies
            ) * 100
            : 0;


    const highPercentage =
        totalAnomalies > 0
            ? (
                dashboardData.severity.high /
                totalAnomalies
            ) * 100
            : 0;


    const extremePercentage =
        totalAnomalies > 0
            ? (
                dashboardData.severity.extreme /
                totalAnomalies
            ) * 100
            : 0;


    /* =====================================================
       RENDER
       ===================================================== */

    return (

        <div className="marine-dashboard">


            {/* =================================================
               HEADER
               ================================================= */}

            <header className="dashboard-header">

                <div className="dashboard-header-left">

                    <div className="dashboard-eyebrow">
                        OCEAN INTELLIGENCE
                    </div>


                    <h1>
                        {getGreeting()}, {firstName}
                    </h1>


                    <p>
                        Monitor ocean conditions,
                        anomalies and emerging patterns.
                    </p>

                </div>


                <div className="dashboard-header-actions">


                    {/* -----------------------------------------
                       PROFILE
                       ----------------------------------------- */}

                    


                    {/* -----------------------------------------
                       LIVE STATUS
                       ----------------------------------------- */}

                    <div className="live-indicator">

                        <span className="status-dot"></span>

                        <span>
                            Live data
                        </span>

                    </div>


                    {/* -----------------------------------------
                       REFRESH
                       ----------------------------------------- */}

                    <button
                        type="button"
                        className="refresh-button"
                        onClick={handleRefresh}
                        disabled={loading}
                    >

                        <RefreshCw
                            size={16}
                            className={
                                loading
                                    ? "spin"
                                    : ""
                            }
                        />

                        <span>
                            {loading
                                ? "Refreshing..."
                                : formatUpdatedTime()
                            }
                        </span>

                    </button>

                </div>

            </header>


            {/* =================================================
               ERROR
               ================================================= */}

            {error && (

                <div className="dashboard-error">

                    <div className="dashboard-error-content">

                        <strong>
                            Unable to load dashboard data
                        </strong>

                        <span>
                            {error}
                        </span>

                    </div>


                    <button
                        type="button"
                        onClick={handleRefresh}
                    >
                        Retry
                    </button>

                </div>

            )}


            {/* =================================================
               AUTHORITY ALERTS
               ================================================= */}

            {activeAlerts.length > 0 && (
                <section className="dashboard-section alert-feed-section">

                    <SectionHeader
                        title="Active marine alerts"
                        subtitle="Official warnings issued by Marine Authorities"
                    />

                    <div className="marine-alert-feed">
                        {activeAlerts.map((alert) => {
                            const severity = (alert.severity || "LOW").toUpperCase();

                            return (
                                <article
                                    className={`marine-alert-card alert-severity-${severity.toLowerCase()}`}
                                    key={alert.id}
                                >
                                    <div className="marine-alert-icon">
                                        <AlertTriangle size={18} />
                                    </div>

                                    <div className="marine-alert-body">
                                        <div className="marine-alert-heading">
                                            <h3>{alert.title}</h3>
                                            <span className="marine-alert-severity">
                                                {severity}
                                            </span>
                                        </div>

                                        {alert.description && (
                                            <p>{alert.description}</p>
                                        )}

                                        <div className="marine-alert-meta">
                                            <span>
                                                <Clock size={12} />
                                                {alert.created_at
                                                    ? new Date(alert.created_at).toLocaleString("en-IN", {
                                                        dateStyle: "medium",
                                                        timeStyle: "short"
                                                    })
                                                    : "Recently issued"}
                                            </span>

                                            {alert.latitude != null && alert.longitude != null && (
                                                <span>
                                                    <MapPin size={12} />
                                                    {Number(alert.latitude).toFixed(2)}, {Number(alert.longitude).toFixed(2)}
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                </article>
                            );
                        })}
                    </div>

                </section>
            )}


            {/* =================================================
               OCEAN AT A GLANCE
               ================================================= */}

            <section className="dashboard-section dashboard-first-section">

                <SectionHeader
                    title="Ocean at a glance"
                    subtitle="Current intelligence across all active data sources"
                />


                <div className="stats-grid">


                    {/* TOTAL OBSERVATIONS */}

                    <StatCard
                        title="Total Observations"
                        value={dashboardData.total_observations.toLocaleString()}
                        subtitle="Across all sources"
                        type="observations"
                        trend="LIVE"
                    />


                    {/* DATA SOURCES */}

                    <StatCard
                        title="Data Sources"
                        value={dashboardData.data_sources.toLocaleString()}
                        subtitle="Active sources"
                        type="sources"
                        trend="LIVE"
                    />


                    {/* TOTAL ANOMALIES */}

                    <StatCard
                        title="Total Anomalies"
                        value={dashboardData.total_anomalies.toLocaleString()}
                        subtitle="Validated anomalies"
                        type="anomalies"
                        trend={`${Number(
                            dashboardData.anomaly_percentage
                        ).toFixed(1)}%`}
                    />


                    {/* HIGH */}

                    <StatCard
                        title="High Severity"
                        value={dashboardData.high_severity.toLocaleString()}
                        subtitle="Require attention"
                        type="high"
                        trend={`${highPercentage.toFixed(1)}%`}
                    />


                    {/* EXTREME */}

                    <StatCard
                        title="Extreme"
                        value={dashboardData.extreme.toLocaleString()}
                        subtitle="Critical anomalies"
                        type="extreme"
                        trend={`${extremePercentage.toFixed(1)}%`}
                    />


                    {/* DATA QUALITY */}

                    <StatCard
                        title="Data Completeness"
                        value={`${Number(
                            dashboardData.data_completeness
                        ).toFixed(1)}%`}
                        subtitle="Overall quality"
                        type="quality"
                        trend="LIVE"
                    />

                </div>

            </section>


            {/* =================================================
               OCEAN ANALYTICS
               ================================================= */}

            <section className="dashboard-section">

                <SectionHeader
                    title="Ocean analytics"
                    subtitle="Environmental indicators and validated anomaly patterns"
                    action="View analytics"
                    onAction={() =>
                        navigate("/analytics")
                    }
                />


                <div className="analytics-grid">


                    {/* -----------------------------------------
                       SST
                       ----------------------------------------- */}

                    <OceanTrendChart
                        latestSst={
                            dashboardData.latest_sst
                        }
                    />


                    {/* -----------------------------------------
                       ANOMALY DISTRIBUTION
                       ----------------------------------------- */}

                    <AnomalyDistribution
                        total={
                            dashboardData.total_anomalies
                        }

                        medium={
                            dashboardData.severity.medium
                        }

                        high={
                            dashboardData.severity.high
                        }

                        extreme={
                            dashboardData.severity.extreme
                        }

                        mediumPercentage={
                            mediumPercentage
                        }

                        highPercentage={
                            highPercentage
                        }

                        extremePercentage={
                            extremePercentage
                        }
                    />

                </div>

            </section>


            {/* =================================================
               DATA QUALITY + INSIGHT
               ================================================= */}

            <section className="dashboard-section">

                <div className="analytics-grid">


                    {/* DATA QUALITY */}

                    <DataQualityCard
                        completeness={
                            dashboardData.data_completeness
                        }
                    />


                    {/* INTELLIGENCE INSIGHT */}

                    <div className="insight-card">

                        <div className="insight-top">

                            <div className="insight-icon">

                                <Activity size={20} />

                            </div>


                            <span>
                                INTELLIGENCE INSIGHT
                            </span>

                        </div>


                        <h3>
                            Ocean activity monitoring is active
                        </h3>


                        <p>

                            {dashboardData.total_anomalies > 0

                                ? `${dashboardData.total_anomalies.toLocaleString()} validated anomalies are currently being monitored across the available ocean observations.`

                                : "No validated anomalies are currently available."
                            }

                        </p>


                        <button
                            type="button"
                            className="insight-button"
                            onClick={() =>
                                navigate("/anomalies")
                            }
                        >

                            Explore anomalies

                            <ArrowUpRight size={16} />

                        </button>

                    </div>

                </div>

            </section>


            {/* =================================================
               OCEAN OBSERVATION MAP
               ================================================= */}

            <section className="dashboard-section">

                <SectionHeader
                    title="Ocean observation map"
                    subtitle="Explore current observations and detected anomalies"
                    action="Open full map"
                    onAction={() =>
                        navigate("/ocean-map")
                    }
                />


                <div className="map-preview">


                    {/* GRID */}

                    <div className="map-grid"></div>


                    {/* MAP CONTENT */}

                    <div className="map-content">


                        {/* MAP TITLE */}

                        <div className="map-title">

                            <Map size={20} />

                            <span>
                                Live Ocean Observations
                            </span>

                        </div>


                        {/* LIVE STATUS */}

                        <div className="map-status">

                            <span className="map-status-dot"></span>

                            <span>
                                Live data
                            </span>

                        </div>


                        {/* OPEN MAP BUTTON */}

                        <button
                            type="button"
                            className="map-open-button"
                            onClick={() =>
                                navigate("/ocean-map")
                            }
                        >

                            <span>
                                Open Ocean Map
                            </span>

                            <ArrowUpRight size={17} />

                        </button>


                        {/* -------------------------------------
                           DECORATIVE MAP POINTS

                           These are visual preview points only.
                           They are NOT hardcoded observations.
                           ------------------------------------- */}

                        <span
                            className="map-point point-one"
                        ></span>

                        <span
                            className="map-point point-two"
                        ></span>

                        <span
                            className="map-point point-three anomaly"
                        ></span>

                        <span
                            className="map-point point-four high"
                        ></span>

                        <span
                            className="map-point point-five"
                        ></span>

                        <span
                            className="map-point point-six extreme"
                        ></span>


                        {/* MAP LEGEND */}

                        <div className="map-legend">

                            <div className="legend-item">

                                <span className="legend-dot normal"></span>

                                <span>
                                    Normal
                                </span>

                            </div>


                            <div className="legend-item">

                                <span className="legend-dot anomaly"></span>

                                <span>
                                    Anomaly
                                </span>

                            </div>


                            <div className="legend-item">

                                <span className="legend-dot high"></span>

                                <span>
                                    High
                                </span>

                            </div>


                            <div className="legend-item">

                                <span className="legend-dot extreme"></span>

                                <span>
                                    Extreme
                                </span>

                            </div>

                        </div>

                    </div>

                </div>

            </section>

        </div>
    );

};


export default MarineUserDashboard;