import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
    AlertTriangle,
    Activity,
    Flame,
    RefreshCw,
    Search,
    MapPin,
    Clock,
    ShieldAlert
} from "lucide-react";

import "./anomalies.css";

const API_BASE =
    process.env.REACT_APP_API_URL || "http://localhost:5000";

const Anomalies = () => {

    const [anomalies, setAnomalies] = useState([]);

    const [summary, setSummary] = useState({
        total_observations: 0,
        total_anomalies: 0,
        normal_count: 0,
        anomaly_percentage: 0,
        severity: {
            medium: 0,
            high: 0,
            extreme: 0
        }
    });

    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [error, setError] = useState("");

    const [search, setSearch] = useState("");
    const [severityFilter, setSeverityFilter] = useState("ALL");


    /* =====================================================
       GET JWT TOKEN
    ===================================================== */

    const getToken = () => {

        return localStorage.getItem("access_token");
    };


    const clearInvalidSession = () => {
        localStorage.removeItem("access_token");
        localStorage.removeItem("token");
        localStorage.removeItem("jwt");
        localStorage.removeItem("jwt_token");
        localStorage.removeItem("user");
    };


    /* =====================================================
       FETCH ANOMALIES
    ===================================================== */

    const fetchAnomalies = useCallback(async () => {

        try {

            setError("");

            const token = getToken();

            if (!token) {
                throw new Error(
                    "Authentication token not found. Please login again."
                );
            }


            const response = await fetch(
                `${API_BASE}/api/anomalies/?limit=1000`,
                {
                    method: "GET",

                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    }
                }
            );


            if (!response.ok) {

                let message = `Server error: ${response.status}`;

                try {
                    const errorData = await response.json();

                    if (errorData?.message) {
                        message = errorData.message;
                    }

                    if (errorData?.msg) {
                        message = errorData.msg;
                    }

                } catch {
                    // Ignore JSON parsing error
                }

                if (response.status === 401 || response.status === 422) {
                    clearInvalidSession();
                    message =
                        "Your session is invalid or expired. Please log in again.";
                }

                throw new Error(message);
            }


            const result = await response.json();


            if (!result.success) {
                throw new Error(
                    result.message || "Unable to load anomaly data."
                );
            }


            setAnomalies(
                Array.isArray(result.anomalies)
                    ? result.anomalies
                    : []
            );

        } catch (err) {

            console.error(
                "Anomaly API error:",
                err
            );

            setError(
                err.message ||
                "Failed to fetch anomaly data."
            );

        }

    }, []);


    /* =====================================================
       FETCH SUMMARY
    ===================================================== */

    const fetchSummary = useCallback(async () => {

        try {

            const token = getToken();

            if (!token) {
                return;
            }


            const response = await fetch(
                `${API_BASE}/api/anomalies/summary`,
                {
                    method: "GET",

                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    }
                }
            );


            if (!response.ok) {

                if (response.status === 401 || response.status === 422) {
                    clearInvalidSession();
                }

                throw new Error(
                    response.status === 401 || response.status === 422
                        ? "Your session is invalid or expired. Please log in again."
                        : `Summary request failed: ${response.status}`
                );

            }


            const result = await response.json();


            if (result.success) {

                setSummary({

                    total_observations:
                        result.total_observations || 0,

                    total_anomalies:
                        result.total_anomalies || 0,

                    normal_count:
                        result.normal_count || 0,

                    anomaly_percentage:
                        result.anomaly_percentage || 0,

                    severity: {

                        medium:
                            result.severity?.medium || 0,

                        high:
                            result.severity?.high || 0,

                        extreme:
                            result.severity?.extreme || 0
                    }
                });

            }

        } catch (err) {

            console.error(
                "Summary API error:",
                err
            );

        }

    }, []);


    /* =====================================================
       INITIAL LOAD
    ===================================================== */

    useEffect(() => {

        const loadData = async () => {

            setLoading(true);

            await Promise.all([
                fetchAnomalies(),
                fetchSummary()
            ]);

            setLoading(false);

        };

        loadData();

    }, [
        fetchAnomalies,
        fetchSummary
    ]);


    /* =====================================================
       REFRESH
    ===================================================== */

    const handleRefresh = async () => {

        setRefreshing(true);

        await Promise.all([
            fetchAnomalies(),
            fetchSummary()
        ]);

        setRefreshing(false);

    };


    /* =====================================================
       SEARCH + FILTER
    ===================================================== */

    const filteredAnomalies = useMemo(() => {

        return anomalies.filter((item) => {

            const severity =
                (
                    item.validated_anomaly_severity ||
                    ""
                ).toUpperCase();


            const type =
                (
                    item.validated_anomaly_type ||
                    ""
                ).toLowerCase();


            const confidence =
                (
                    item.validated_anomaly_confidence ||
                    ""
                ).toLowerCase();


            const latitude =
                String(item.latitude ?? "");


            const longitude =
                String(item.longitude ?? "");


            const searchText =
                search.toLowerCase().trim();


            const matchesSearch =
                !searchText ||
                type.includes(searchText) ||
                confidence.includes(searchText) ||
                latitude.includes(searchText) ||
                longitude.includes(searchText);


            const matchesSeverity =
                severityFilter === "ALL" ||
                severity === severityFilter;


            return (
                matchesSearch &&
                matchesSeverity
            );

        });

    }, [
        anomalies,
        search,
        severityFilter
    ]);


    /* =====================================================
       FORMAT DATE
    ===================================================== */

    const formatDate = (value) => {

        if (!value) {
            return "--";
        }

        const date = new Date(value);

        if (Number.isNaN(date.getTime())) {
            return value;
        }

        return date.toLocaleString(
            "en-IN",
            {
                dateStyle: "medium",
                timeStyle: "short"
            }
        );

    };


    /* =====================================================
       SEVERITY CLASS
    ===================================================== */

    const getSeverityClass = (severity) => {

        const value =
            String(severity || "NORMAL")
                .toLowerCase();

        if (value === "extreme") {
            return "severity-extreme";
        }

        if (value === "high") {
            return "severity-high";
        }

        if (value === "medium") {
            return "severity-medium";
        }

        return "severity-normal";
    };


    /* =====================================================
       RENDER
    ===================================================== */

    return (

        <div className="anomalies-page">

            {/* =================================================
                PAGE HEADER
            ================================================= */}

            <div className="anomalies-header">

                <div>

                    <div className="page-eyebrow">
                        OCEAN INTELLIGENCE
                    </div>

                    <h1>
                        Anomalies
                    </h1>

                    <p>
                        Monitor validated ocean anomalies,
                        severity, confidence, and location.
                    </p>

                </div>


                <div className="anomalies-header-actions">

                    <div className="live-data-badge">

                        <span className="live-dot"></span>

                        Live Data

                    </div>


                    <button
                        className="refresh-btn"
                        onClick={handleRefresh}
                        disabled={refreshing}
                    >

                        <RefreshCw
                            size={16}
                            className={
                                refreshing
                                    ? "spin"
                                    : ""
                            }
                        />

                        {refreshing
                            ? "Refreshing..."
                            : "Refresh"
                        }

                    </button>

                </div>

            </div>


            {/* =================================================
                SUMMARY CARDS
            ================================================= */}

            <div className="anomaly-summary-grid">


                {/* TOTAL */}

                <div className="anomaly-summary-card">

                    <div className="summary-icon summary-icon-normal">

                        <AlertTriangle size={22} />

                    </div>

                    <div className="summary-content">

                        <span className="summary-label">
                            Total Anomalies
                        </span>

                        <strong>
                            {summary.total_anomalies.toLocaleString()}
                        </strong>

                        <small>
                            Validated observations
                        </small>

                    </div>

                </div>


                {/* MEDIUM */}

                <div className="anomaly-summary-card">

                    <div className="summary-icon summary-icon-medium">

                        <Activity size={22} />

                    </div>

                    <div className="summary-content">

                        <span className="summary-label">
                            Medium
                        </span>

                        <strong>
                            {summary.severity.medium.toLocaleString()}
                        </strong>

                        <small>
                            Moderate severity
                        </small>

                    </div>

                </div>


                {/* HIGH */}

                <div className="anomaly-summary-card">

                    <div className="summary-icon summary-icon-high">

                        <ShieldAlert size={22} />

                    </div>

                    <div className="summary-content">

                        <span className="summary-label">
                            High
                        </span>

                        <strong>
                            {summary.severity.high.toLocaleString()}
                        </strong>

                        <small>
                            Requires attention
                        </small>

                    </div>

                </div>


                {/* EXTREME */}

                <div className="anomaly-summary-card">

                    <div className="summary-icon summary-icon-extreme">

                        <Flame size={22} />

                    </div>

                    <div className="summary-content">

                        <span className="summary-label">
                            Extreme
                        </span>

                        <strong>
                            {summary.severity.extreme.toLocaleString()}
                        </strong>

                        <small>
                            Critical anomalies
                        </small>

                    </div>

                </div>

            </div>


            {/* =================================================
                ERROR
            ================================================= */}

            {error && (

                <div className="anomaly-error">

                    <div className="error-icon">

                        <AlertTriangle size={20} />

                    </div>

                    <div>

                        <strong>
                            Unable to load anomaly data
                        </strong>

                        <p>
                            {error}
                        </p>

                    </div>

                </div>

            )}


            {/* =================================================
                DATA CARD
            ================================================= */}

            <div className="anomaly-data-card">


                <div className="data-card-header">

                    <div>

                        <h2>
                            Validated Anomalies
                        </h2>

                        <p>
                            Detected and validated ocean
                            anomaly observations
                        </p>

                    </div>


                    <div className="record-count">

                        {loading
                            ? "Loading..."
                            : `${filteredAnomalies.length} records`
                        }

                    </div>

                </div>


                {/* =================================================
                    FILTERS
                ================================================= */}

                <div className="anomaly-filters">

                    <div className="search-box">

                        <Search size={18} />

                        <input
                            type="text"
                            placeholder="Search anomalies..."
                            value={search}
                            onChange={(e) =>
                                setSearch(e.target.value)
                            }
                        />

                    </div>


                    <select
                        value={severityFilter}
                        onChange={(e) =>
                            setSeverityFilter(e.target.value)
                        }
                        className="severity-select"
                    >

                        <option value="ALL">
                            All severity
                        </option>

                        <option value="MEDIUM">
                            Medium
                        </option>

                        <option value="HIGH">
                            High
                        </option>

                        <option value="EXTREME">
                            Extreme
                        </option>

                    </select>

                </div>


                {/* =================================================
                    TABLE
                ================================================= */}

                <div className="anomaly-table-wrapper">

                    {loading ? (

                        <div className="anomaly-loading">

                            <RefreshCw
                                size={24}
                                className="spin"
                            />

                            <span>
                                Loading anomaly data...
                            </span>

                        </div>

                    ) : filteredAnomalies.length === 0 ? (

                        <div className="anomaly-empty">

                            <AlertTriangle
                                size={32}
                            />

                            <h3>
                                No anomalies found
                            </h3>

                            <p>
                                There are no validated anomalies
                                matching the current filters.
                            </p>

                        </div>

                    ) : (

                        <table className="anomaly-table">

                            <thead>

                                <tr>

                                    <th>
                                        Time
                                    </th>

                                    <th>
                                        Location
                                    </th>

                                    <th>
                                        Anomaly Type
                                    </th>

                                    <th>
                                        Severity
                                    </th>

                                    <th>
                                        Confidence
                                    </th>

                                    <th>
                                        Validation Score
                                    </th>

                                    <th>
                                        Agreement
                                    </th>

                                </tr>

                            </thead>


                            <tbody>

                                {filteredAnomalies.map(
                                    (item) => (

                                        <tr
                                            key={
                                                item.id
                                            }
                                        >

                                            {/* TIME */}

                                            <td>

                                                <div className="time-cell">

                                                    <Clock
                                                        size={15}
                                                    />

                                                    <span>
                                                        {formatDate(
                                                            item.time
                                                        )}
                                                    </span>

                                                </div>

                                            </td>


                                            {/* LOCATION */}

                                            <td>

                                                <div className="location-cell">

                                                    <MapPin
                                                        size={15}
                                                    />

                                                    <div>

                                                        <strong>
                                                            {Number(
                                                                item.latitude
                                                            ).toFixed(4)}
                                                            °
                                                        </strong>

                                                        <span>
                                                            {Number(
                                                                item.longitude
                                                            ).toFixed(4)}
                                                            °
                                                        </span>

                                                    </div>

                                                </div>

                                            </td>


                                            {/* TYPE */}

                                            <td>

                                                <span className="type-text">

                                                    {
                                                        item.validated_anomaly_type ||
                                                        "Unknown"
                                                    }

                                                </span>

                                            </td>


                                            {/* SEVERITY */}

                                            <td>

                                                <span
                                                    className={`severity-badge ${getSeverityClass(
                                                        item.validated_anomaly_severity
                                                    )}`}
                                                >

                                                    {
                                                        item.validated_anomaly_severity ||
                                                        "NORMAL"
                                                    }

                                                </span>

                                            </td>


                                            {/* CONFIDENCE */}

                                            <td>

                                                {
                                                    item.validated_anomaly_confidence ||
                                                    "--"
                                                }

                                            </td>


                                            {/* VALIDATION */}

                                            <td>

                                                {
                                                    item.validation_score !==
                                                        null &&
                                                    item.validation_score !==
                                                        undefined
                                                        ? Number(
                                                            item.validation_score
                                                        ).toFixed(3)
                                                        : "--"
                                                }

                                            </td>


                                            {/* AGREEMENT */}

                                            <td>

                                                <span className="agreement-badge">

                                                    {
                                                        item.model_agreement ||
                                                        "--"
                                                    }

                                                </span>

                                            </td>

                                        </tr>

                                    )
                                )}

                            </tbody>

                        </table>

                    )}

                </div>

            </div>

        </div>
    );
};

export default Anomalies;