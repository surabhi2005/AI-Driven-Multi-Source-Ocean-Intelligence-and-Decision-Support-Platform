import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
    Activity,
    AlertTriangle,
    BarChart3,
    Database,
    Droplets,
    RefreshCw,
    Waves,
    Wind,
    Gauge,
    TrendingUp
} from "lucide-react";

import "./Analytics.css";

const API_BASE =
    process.env.REACT_APP_API_URL || "http://127.0.0.1:5000";

function Analytics() {

    const [oceanData, setOceanData] = useState([]);
    const [anomalySummary, setAnomalySummary] = useState(null);

    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);

    const [error, setError] = useState("");

    /* =====================================================
       GET JWT TOKEN
    ===================================================== */

    const getToken = () => {
        return (
            localStorage.getItem("access_token") ||
            localStorage.getItem("token") ||
            sessionStorage.getItem("access_token") ||
            sessionStorage.getItem("token")
        );
    };


    /* =====================================================
       API REQUEST
    ===================================================== */

    const apiRequest = async (url) => {

        const token = getToken();

        const headers = {
            "Content-Type": "application/json"
        };

        if (token) {
            headers.Authorization = `Bearer ${token}`;
        }

        const response = await fetch(
            `${API_BASE}${url}`,
            {
                method: "GET",
                headers
            }
        );

        if (!response.ok) {

            let message = `Request failed: ${response.status}`;

            try {
                const errorData = await response.json();

                message =
                    errorData.message ||
                    errorData.error ||
                    message;

            } catch (e) {
                // Ignore JSON parsing error
            }

            throw new Error(message);
        }

        return response.json();
    };


    /* =====================================================
       LOAD ANALYTICS DATA
    ===================================================== */

    const loadAnalytics = useCallback(
        async (isRefresh = false) => {

            try {

                if (isRefresh) {
                    setRefreshing(true);
                } else {
                    setLoading(true);
                }

                setError("");

                /* -----------------------------------------
                   Ocean observations
                ----------------------------------------- */

                const oceanResponse =
                    await apiRequest(
                        "/api/ocean/data?limit=1000"
                    );

                if (!oceanResponse.success) {
                    throw new Error(
                        oceanResponse.message ||
                        "Unable to load ocean data."
                    );
                }

                const observations =
                    Array.isArray(oceanResponse.data)
                        ? oceanResponse.data
                        : [];

                setOceanData(observations);


                /* -----------------------------------------
                   Anomaly summary
                ----------------------------------------- */

                try {

                    const anomalyResponse =
                        await apiRequest(
                            "/api/anomalies/summary"
                        );

                    if (anomalyResponse.success) {

                        setAnomalySummary(
                            anomalyResponse
                        );

                    }

                } catch (anomalyError) {

                    console.warn(
                        "Anomaly summary unavailable:",
                        anomalyError
                    );

                    setAnomalySummary(null);
                }

            } catch (err) {

                console.error(
                    "Analytics loading error:",
                    err
                );

                setError(
                    err.message ||
                    "Unable to load analytics data."
                );

            } finally {

                setLoading(false);
                setRefreshing(false);
            }

        },
        []
    );


    /* =====================================================
       INITIAL LOAD
    ===================================================== */

    useEffect(() => {

        loadAnalytics();

    }, [loadAnalytics]);


    /* =====================================================
       CALCULATE STATISTICS
    ===================================================== */

    const statistics = useMemo(() => {

        if (!oceanData.length) {

            return {
                observations: 0,
                avgSst: null,
                avgWave: null,
                avgWind: null,
                avgCurrent: null,
                avgSalinity: null,
                avgSstAnomaly: null,
                dataQuality: null
            };
        }


        const average = (field) => {

            const values = oceanData
                .map(item => Number(item[field]))
                .filter(value => Number.isFinite(value));

            if (!values.length) {
                return null;
            }

            return (
                values.reduce(
                    (sum, value) => sum + value,
                    0
                ) / values.length
            );
        };


        const qualityValues = oceanData
            .map(item => Number(item.data_quality_level))
            .filter(value => Number.isFinite(value));


        return {

            observations: oceanData.length,

            avgSst: average("sst"),

            avgWave: average("wave_height"),

            avgWind: average("wind_speed"),

            avgCurrent: average("current_speed"),

            avgSalinity: average("salinity"),

            avgSstAnomaly: average("sst_anomaly"),

            dataQuality:
                qualityValues.length
                    ? qualityValues.reduce(
                        (sum, value) => sum + value,
                        0
                    ) / qualityValues.length
                    : null
        };

    }, [oceanData]);


    /* =====================================================
       FORMAT NUMBER
    ===================================================== */

    const formatValue = (
        value,
        decimals = 2,
        suffix = ""
    ) => {

        if (
            value === null ||
            value === undefined ||
            Number.isNaN(Number(value))
        ) {
            return "--";
        }

        return `${Number(value).toFixed(decimals)}${suffix}`;
    };


    /* =====================================================
       ANOMALY VALUES
    ===================================================== */

    const anomalyData = {

        total:
            anomalySummary?.total_anomalies ?? 0,

        normal:
            anomalySummary?.normal_count ?? 0,

        medium:
            anomalySummary?.severity?.medium ?? 0,

        high:
            anomalySummary?.severity?.high ?? 0,

        extreme:
            anomalySummary?.severity?.extreme ?? 0
    };


    /* =====================================================
       RENDER
    ===================================================== */

    return (

        <div className="analytics-page">

            {/* =================================================
                PAGE HEADER
            ================================================= */}

            <div className="analytics-header">

                <div>

                    <div className="analytics-eyebrow">
                        OCEAN INTELLIGENCE
                    </div>

                    <h1>
                        Analytics
                    </h1>

                    <p>
                        Analyze historical ocean trends,
                        anomalies, and environmental indicators.
                    </p>

                </div>


                <div className="analytics-header-actions">

                    <div className="analytics-live">

                        <span className="live-dot"></span>

                        Live Data

                    </div>


                    <button
                        className="analytics-refresh"
                        onClick={() =>
                            loadAnalytics(true)
                        }
                        disabled={refreshing}
                    >

                        <RefreshCw
                            size={17}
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
                ERROR
            ================================================= */}

            {error && (

                <div className="analytics-error">

                    <AlertTriangle size={22} />

                    <div>

                        <strong>
                            Unable to load analytics data
                        </strong>

                        <span>
                            {error}
                        </span>

                    </div>

                </div>

            )}


            {/* =================================================
                LOADING
            ================================================= */}

            {loading && (

                <div className="analytics-loading">

                    <RefreshCw
                        size={25}
                        className="spin"
                    />

                    Loading ocean analytics...

                </div>

            )}


            {/* =================================================
                KEY INDICATORS
            ================================================= */}

            {!loading && (

                <>

                    <section className="analytics-section">

                        <div className="section-heading">

                            <div>

                                <h2>
                                    Ocean indicators
                                </h2>

                                <p>
                                    Current statistics calculated
                                    from available ocean observations.
                                </p>

                            </div>

                        </div>


                        <div className="analytics-cards">

                            {/* Observations */}

                            <div className="analytics-card">

                                <div className="card-top">

                                    <div className="card-icon purple">
                                        <Database size={21} />
                                    </div>

                                </div>

                                <div className="card-value">

                                    {statistics.observations.toLocaleString()}

                                </div>

                                <div className="card-title">
                                    Total Observations
                                </div>

                                <div className="card-description">
                                    Available ocean records
                                </div>

                            </div>


                            {/* SST */}

                            <div className="analytics-card">

                                <div className="card-top">

                                    <div className="card-icon teal">
                                        <Droplets size={21} />
                                    </div>

                                </div>

                                <div className="card-value">

                                    {formatValue(
                                        statistics.avgSst,
                                        2,
                                        "°C"
                                    )}

                                </div>

                                <div className="card-title">
                                    Average SST
                                </div>

                                <div className="card-description">
                                    Sea surface temperature
                                </div>

                            </div>


                            {/* Wave */}

                            <div className="analytics-card">

                                <div className="card-top">

                                    <div className="card-icon orange">
                                        <Waves size={21} />
                                    </div>

                                </div>

                                <div className="card-value">

                                    {formatValue(
                                        statistics.avgWave,
                                        2,
                                        " m"
                                    )}

                                </div>

                                <div className="card-title">
                                    Wave Height
                                </div>

                                <div className="card-description">
                                    Average wave height
                                </div>

                            </div>


                            {/* Wind */}

                            <div className="analytics-card">

                                <div className="card-top">

                                    <div className="card-icon pink">
                                        <Wind size={21} />
                                    </div>

                                </div>

                                <div className="card-value">

                                    {formatValue(
                                        statistics.avgWind,
                                        2,
                                        " m/s"
                                    )}

                                </div>

                                <div className="card-title">
                                    Wind Speed
                                </div>

                                <div className="card-description">
                                    Average wind speed
                                </div>

                            </div>


                            {/* Current */}

                            <div className="analytics-card">

                                <div className="card-top">

                                    <div className="card-icon teal">
                                        <Activity size={21} />
                                    </div>

                                </div>

                                <div className="card-value">

                                    {formatValue(
                                        statistics.avgCurrent,
                                        2,
                                        " m/s"
                                    )}

                                </div>

                                <div className="card-title">
                                    Current Speed
                                </div>

                                <div className="card-description">
                                    Average ocean current
                                </div>

                            </div>


                            {/* Salinity */}

                            <div className="analytics-card">

                                <div className="card-top">

                                    <div className="card-icon blue">
                                        <Gauge size={21} />
                                    </div>

                                </div>

                                <div className="card-value">

                                    {formatValue(
                                        statistics.avgSalinity,
                                        2
                                    )}

                                </div>

                                <div className="card-title">
                                    Average Salinity
                                </div>

                                <div className="card-description">
                                    Sea water salinity
                                </div>

                            </div>

                        </div>

                    </section>


                    {/* =================================================
                        ANALYTICS GRID
                    ================================================= */}

                    <section className="analytics-section">

                        <div className="section-heading">

                            <div>

                                <h2>
                                    Ocean analytics
                                </h2>

                                <p>
                                    Environmental indicators and
                                    validated anomaly patterns.
                                </p>

                            </div>

                        </div>


                        <div className="analytics-grid">


                            {/* =========================================
                                SST ANOMALY
                            ========================================= */}

                            <div className="analytics-panel">

                                <div className="panel-header">

                                    <div>

                                        <span className="panel-label">
                                            SEA SURFACE TEMPERATURE
                                        </span>

                                        <h3>
                                            {formatValue(
                                                statistics.avgSst,
                                                2,
                                                "°C"
                                            )}
                                        </h3>

                                        <p>
                                            Average observed temperature
                                        </p>

                                    </div>

                                    <div className="panel-icon teal">
                                        <TrendingUp size={21} />
                                    </div>

                                </div>


                                <div className="metric-row">

                                    <span>
                                        SST anomaly
                                    </span>

                                    <strong>
                                        {formatValue(
                                            statistics.avgSstAnomaly,
                                            3,
                                            "°C"
                                        )}
                                    </strong>

                                </div>


                                <div className="metric-bar">

                                    <div
                                        className="metric-bar-fill teal-fill"
                                        style={{
                                            width: `${Math.min(
                                                Math.abs(
                                                    statistics.avgSstAnomaly || 0
                                                ) * 20,
                                                100
                                            )}%`
                                        }}
                                    />

                                </div>


                                <div className="panel-footer">

                                    <span>
                                        Positive values indicate
                                        warmer-than-normal conditions.
                                    </span>

                                </div>

                            </div>


                            {/* =========================================
                                ANOMALY DISTRIBUTION
                            ========================================= */}

                            <div className="analytics-panel">

                                <div className="panel-header">

                                    <div>

                                        <span className="panel-label">
                                            ANOMALY DISTRIBUTION
                                        </span>

                                        <h3>
                                            {anomalyData.total}
                                        </h3>

                                        <p>
                                            Validated anomalies
                                        </p>

                                    </div>

                                    <div className="panel-icon pink">
                                        <AlertTriangle size={21} />
                                    </div>

                                </div>


                                {/* Medium */}

                                <div className="distribution-row">

                                    <div className="distribution-title">

                                        <span className="legend-dot medium"></span>

                                        <span>
                                            Medium
                                        </span>

                                        <strong>
                                            {anomalyData.medium}
                                        </strong>

                                    </div>

                                    <div className="distribution-bar">

                                        <div
                                            className="distribution-fill medium-fill"
                                            style={{
                                                width:
                                                    anomalyData.total
                                                        ? `${(
                                                            anomalyData.medium /
                                                            anomalyData.total
                                                        ) * 100}%`
                                                        : "0%"
                                            }}
                                        />

                                    </div>

                                </div>


                                {/* High */}

                                <div className="distribution-row">

                                    <div className="distribution-title">

                                        <span className="legend-dot high"></span>

                                        <span>
                                            High
                                        </span>

                                        <strong>
                                            {anomalyData.high}
                                        </strong>

                                    </div>

                                    <div className="distribution-bar">

                                        <div
                                            className="distribution-fill high-fill"
                                            style={{
                                                width:
                                                    anomalyData.total
                                                        ? `${(
                                                            anomalyData.high /
                                                            anomalyData.total
                                                        ) * 100}%`
                                                        : "0%"
                                            }}
                                        />

                                    </div>

                                </div>


                                {/* Extreme */}

                                <div className="distribution-row">

                                    <div className="distribution-title">

                                        <span className="legend-dot extreme"></span>

                                        <span>
                                            Extreme
                                        </span>

                                        <strong>
                                            {anomalyData.extreme}
                                        </strong>

                                    </div>

                                    <div className="distribution-bar">

                                        <div
                                            className="distribution-fill extreme-fill"
                                            style={{
                                                width:
                                                    anomalyData.total
                                                        ? `${(
                                                            anomalyData.extreme /
                                                            anomalyData.total
                                                        ) * 100}%`
                                                        : "0%"
                                            }}
                                        />

                                    </div>

                                </div>

                            </div>

                        </div>

                    </section>


                    {/* =================================================
                        DATA SUMMARY
                    ================================================= */}

                    <section className="analytics-section">

                        <div className="analytics-panel wide-panel">

                            <div className="panel-header">

                                <div>

                                    <span className="panel-label">
                                        DATA SUMMARY
                                    </span>

                                    <h3>
                                        Ocean observation quality
                                    </h3>

                                    <p>
                                        Summary of the data currently
                                        available from the Ocean Intelligence
                                        backend.
                                    </p>

                                </div>

                                <div className="panel-icon purple">
                                    <BarChart3 size={21} />
                                </div>

                            </div>


                            <div className="summary-grid">

                                <div className="summary-item">

                                    <span>
                                        Observations
                                    </span>

                                    <strong>
                                        {statistics.observations.toLocaleString()}
                                    </strong>

                                </div>


                                <div className="summary-item">

                                    <span>
                                        Total anomalies
                                    </span>

                                    <strong>
                                        {anomalyData.total}
                                    </strong>

                                </div>


                                <div className="summary-item">

                                    <span>
                                        Anomaly percentage
                                    </span>

                                    <strong>
                                        {anomalySummary?.anomaly_percentage != null
                                            ? `${Number(
                                                anomalySummary.anomaly_percentage
                                            ).toFixed(2)}%`
                                            : "--"
                                        }
                                    </strong>

                                </div>


                                <div className="summary-item">

                                    <span>
                                        Data quality
                                    </span>

                                    <strong>
                                        {formatValue(
                                            statistics.dataQuality,
                                            2
                                        )}
                                    </strong>

                                </div>

                            </div>

                        </div>

                    </section>


                    {/* =================================================
                        RECENT DATA
                    ================================================= */}

                    <section className="analytics-section">

                        <div className="analytics-panel table-panel">

                            <div className="table-header">

                                <div>

                                    <span className="panel-label">
                                        RECENT OBSERVATIONS
                                    </span>

                                    <h3>
                                        Ocean measurements
                                    </h3>

                                </div>

                                <span className="record-count">
                                    {oceanData.length} records
                                </span>

                            </div>


                            <div className="table-wrapper">

                                <table>

                                    <thead>

                                        <tr>

                                            <th>
                                                Time
                                            </th>

                                            <th>
                                                Latitude
                                            </th>

                                            <th>
                                                Longitude
                                            </th>

                                            <th>
                                                SST
                                            </th>

                                            <th>
                                                Wave
                                            </th>

                                            <th>
                                                Wind
                                            </th>

                                            <th>
                                                Salinity
                                            </th>

                                        </tr>

                                    </thead>


                                    <tbody>

                                        {oceanData
                                            .slice(0, 10)
                                            .map(
                                                (row, index) => (

                                                    <tr
                                                        key={
                                                            row.id ||
                                                            `${row.time}-${index}`
                                                        }
                                                    >

                                                        <td>
                                                            {row.time
                                                                ? new Date(
                                                                    row.time
                                                                ).toLocaleString()
                                                                : "--"
                                                            }
                                                        </td>

                                                        <td>
                                                            {formatValue(
                                                                row.latitude,
                                                                3
                                                            )}
                                                        </td>

                                                        <td>
                                                            {formatValue(
                                                                row.longitude,
                                                                3
                                                            )}
                                                        </td>

                                                        <td>
                                                            {formatValue(
                                                                row.sst,
                                                                2,
                                                                "°C"
                                                            )}
                                                        </td>

                                                        <td>
                                                            {formatValue(
                                                                row.wave_height,
                                                                2,
                                                                " m"
                                                            )}
                                                        </td>

                                                        <td>
                                                            {formatValue(
                                                                row.wind_speed,
                                                                2,
                                                                " m/s"
                                                            )}
                                                        </td>

                                                        <td>
                                                            {formatValue(
                                                                row.salinity,
                                                                2
                                                            )}
                                                        </td>

                                                    </tr>

                                                )
                                            )
                                        }

                                    </tbody>

                                </table>

                            </div>

                        </div>

                    </section>

                </>

            )}

        </div>
    );
}

export default Analytics;