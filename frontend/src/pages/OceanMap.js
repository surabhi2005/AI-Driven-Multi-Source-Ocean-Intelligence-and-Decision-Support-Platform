import React, {
    useCallback,
    useEffect,
    useMemo,
    useState
} from "react";

import {
    MapContainer,
    TileLayer,
    CircleMarker,
    Popup
} from "react-leaflet";

import {
    RefreshCw,
    MapPin,
    Waves,
    AlertTriangle,
    Clock
} from "lucide-react";

import "leaflet/dist/leaflet.css";
import "./ocean-map.css";


const API_URL = "http://127.0.0.1:5000";


// ============================================================
// TOKEN
// ============================================================

const getToken = () => {

    return (
        localStorage.getItem("access_token") ||
        localStorage.getItem("token") ||
        localStorage.getItem("jwt_token")
    );
};


// ============================================================
// SAFE NUMBER
// ============================================================

const safeNumber = (value) => {

    const number = Number(value);

    return Number.isFinite(number)
        ? number
        : null;
};


// ============================================================
// SEVERITY
// ============================================================

const getSeverity = (item) => {

    const anomaly =
        Number(item.validated_anomaly) === 1;

    if (!anomaly) {
        return "NORMAL";
    }

    const severity =
        String(
            item.validated_anomaly_severity || "ANOMALY"
        ).toUpperCase();

    if (severity === "EXTREME") {
        return "EXTREME";
    }

    if (severity === "HIGH") {
        return "HIGH";
    }

    return "ANOMALY";
};


// ============================================================
// COLORS
// ============================================================

const getSeverityColor = (item) => {

    const severity = getSeverity(item);

    switch (severity) {

        case "NORMAL":
            return "#7BD8CE";

        case "ANOMALY":
            return "#45A9A9";

        case "HIGH":
            return "#E49A25";

        case "EXTREME":
            return "#C43D62";

        default:
            return "#7BD8CE";
    }
};


// ============================================================
// FORMAT TIME
// ============================================================

const formatTime = (value) => {

    if (!value) {
        return "Unknown";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return String(value);
    }

    return date.toLocaleString();
};


// ============================================================
// REMOVE DUPLICATE COORDINATES
// ============================================================

const removeDuplicatePoints = (points) => {

    const seen = new Set();

    return points.filter((item) => {

        const lat = safeNumber(item.latitude);
        const lon = safeNumber(item.longitude);

        if (lat === null || lon === null) {
            return false;
        }

        const key =
            `${lat.toFixed(4)}_${lon.toFixed(4)}`;

        if (seen.has(key)) {
            return false;
        }

        seen.add(key);

        return true;
    });
};


// ============================================================
// LIMIT POINTS
// ============================================================

const samplePoints = (points, maxPoints = 500) => {

    if (points.length <= maxPoints) {
        return points;
    }

    // Keep points distributed through the dataset
    const step =
        points.length / maxPoints;

    const result = [];

    for (
        let i = 0;
        i < points.length;
        i += step
    ) {

        result.push(
            points[Math.floor(i)]
        );

        if (result.length >= maxPoints) {
            break;
        }
    }

    return result;
};


// ============================================================
// OCEAN MAP
// ============================================================

const OceanMap = () => {

    const [data, setData] = useState([]);

    const [loading, setLoading] =
        useState(true);

    const [error, setError] =
        useState("");

    const [lastUpdated, setLastUpdated] =
        useState(null);

    const [autoRefresh, setAutoRefresh] =
        useState(true);


    // ========================================================
    // FETCH MAP DATA
    // ========================================================

    const fetchOceanMap = useCallback(
        async () => {

            try {

                setError("");

                const token = getToken();

                if (!token) {

                    setError(
                        "Authentication token not found. Please login again."
                    );

                    setLoading(false);

                    return;
                }


                const response = await fetch(
                    `${API_URL}/api/ocean/map?limit=1000`,
                    {
                        method: "GET",

                        headers: {
                            Authorization:
                                `Bearer ${token}`,

                            "Content-Type":
                                "application/json"
                        }
                    }
                );


                if (response.status === 401) {

                    setError(
                        "Your session has expired. Please login again."
                    );

                    setLoading(false);

                    return;
                }


                if (response.status === 403) {

                    setError(
                        "You do not have permission to view ocean map data."
                    );

                    setLoading(false);

                    return;
                }


                if (!response.ok) {

                    throw new Error(
                        `Server error: ${response.status}`
                    );
                }


                const result =
                    await response.json();


                if (!result.success) {

                    throw new Error(
                        result.message ||
                        "Unable to load ocean data."
                    );
                }


                const rawData =
                    Array.isArray(result.data)
                        ? result.data
                        : [];


                // Remove invalid coordinates
                const validData =
                    rawData.filter((item) => {

                        const lat =
                            safeNumber(item.latitude);

                        const lon =
                            safeNumber(item.longitude);

                        return (
                            lat !== null &&
                            lon !== null &&
                            lat >= -90 &&
                            lat <= 90 &&
                            lon >= -180 &&
                            lon <= 180
                        );
                    });


                // Remove duplicate coordinates
                const uniqueData =
                    removeDuplicatePoints(
                        validData
                    );


                // Keep map lightweight
                const displayData =
                    samplePoints(
                        uniqueData,
                        500
                    );


                setData(displayData);

                setLastUpdated(
                    new Date()
                );

            } catch (err) {

                console.error(
                    "Ocean map error:",
                    err
                );

                setError(
                    err.message ||
                    "Unable to connect to Ocean Intelligence backend."
                );

            } finally {

                setLoading(false);
            }

        },
        []
    );


    // ========================================================
    // INITIAL LOAD
    // ========================================================

    useEffect(() => {

        fetchOceanMap();

    }, [fetchOceanMap]);


    // ========================================================
    // AUTO REFRESH
    // ========================================================

    useEffect(() => {

        if (!autoRefresh) {
            return;
        }


        const interval =
            setInterval(() => {

                fetchOceanMap();

            }, 30000);


        return () => {

            clearInterval(interval);

        };

    }, [
        autoRefresh,
        fetchOceanMap
    ]);


    // ========================================================
    // SUMMARY
    // ========================================================

    const summary = useMemo(() => {

        const total =
            data.length;


        const anomalies =
            data.filter(
                item =>
                    Number(
                        item.validated_anomaly
                    ) === 1
            ).length;


        const high =
            data.filter(
                item =>
                    getSeverity(item) === "HIGH"
            ).length;


        const extreme =
            data.filter(
                item =>
                    getSeverity(item) === "EXTREME"
            ).length;


        return {
            total,
            anomalies,
            high,
            extreme
        };

    }, [data]);


    // ========================================================
    // DEFAULT MAP POSITION
    // ========================================================

    const defaultCenter = [
        10,
        70
    ];


    return (

        <div className="ocean-map-page">


            {/* ==================================================
                HEADER
            ================================================== */}

            <div className="ocean-map-header">

                <div>

                    <div className="ocean-map-eyebrow">
                        OCEAN INTELLIGENCE
                    </div>

                    <h1>
                        Ocean Map
                    </h1>

                    <p>
                        Explore real-time ocean observations,
                        anomalies, and environmental conditions.
                    </p>

                </div>


                <div className="ocean-map-actions">

                    <div className="map-live-status">

                        <span className="live-dot"></span>

                        Live Data

                    </div>


                    <button
                        className="map-refresh-button"
                        onClick={fetchOceanMap}
                        disabled={loading}
                    >

                        <RefreshCw
                            size={16}
                            className={
                                loading
                                    ? "spinning"
                                    : ""
                            }
                        />

                        Refresh

                    </button>

                </div>

            </div>


            {/* ==================================================
                SUMMARY
            ================================================== */}

            <div className="map-summary">

                <div className="map-summary-card">

                    <MapPin size={18} />

                    <div>

                        <span>
                            Observations
                        </span>

                        <strong>
                            {summary.total.toLocaleString()}
                        </strong>

                    </div>

                </div>


                <div className="map-summary-card">

                    <AlertTriangle size={18} />

                    <div>

                        <span>
                            Anomalies
                        </span>

                        <strong>
                            {summary.anomalies.toLocaleString()}
                        </strong>

                    </div>

                </div>


                <div className="map-summary-card high">

                    <AlertTriangle size={18} />

                    <div>

                        <span>
                            High
                        </span>

                        <strong>
                            {summary.high.toLocaleString()}
                        </strong>

                    </div>

                </div>


                <div className="map-summary-card extreme">

                    <AlertTriangle size={18} />

                    <div>

                        <span>
                            Extreme
                        </span>

                        <strong>
                            {summary.extreme.toLocaleString()}
                        </strong>

                    </div>

                </div>


                <div className="map-summary-card">

                    <Clock size={18} />

                    <div>

                        <span>
                            Updated
                        </span>

                        <strong>
                            {lastUpdated
                                ? lastUpdated.toLocaleTimeString()
                                : "--"}
                        </strong>

                    </div>

                </div>

            </div>


            {/* ==================================================
                ERROR
            ================================================== */}

            {error && (

                <div className="map-error">

                    <AlertTriangle size={18} />

                    <div>

                        <strong>
                            Unable to load ocean data
                        </strong>

                        <span>
                            {error}
                        </span>

                    </div>

                </div>

            )}


            {/* ==================================================
                MAP CARD
            ================================================== */}

            <div className="ocean-map-card">


                <div className="map-card-header">

                    <div>

                        <h2>
                            Live Ocean Observations
                        </h2>

                        <p>
                            Observation points and validated
                            anomaly regions
                        </p>

                    </div>


                    <label className="auto-refresh">

                        <input
                            type="checkbox"
                            checked={autoRefresh}
                            onChange={(e) =>
                                setAutoRefresh(
                                    e.target.checked
                                )
                            }
                        />

                        Auto refresh

                    </label>

                </div>


                <div className="leaflet-map-wrapper">

                    <MapContainer
                        center={defaultCenter}
                        zoom={3}
                        minZoom={2}
                        maxZoom={12}
                        scrollWheelZoom={true}
                        className="leaflet-map"
                    >

                        <TileLayer
                            attribution="&copy; OpenStreetMap contributors"
                            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                        />


                        {/* ======================================
                            OBSERVATION POINTS
                        ====================================== */}

                        {data.map(
                            (item, index) => {

                                const lat =
                                    safeNumber(
                                        item.latitude
                                    );

                                const lon =
                                    safeNumber(
                                        item.longitude
                                    );


                                if (
                                    lat === null ||
                                    lon === null
                                ) {
                                    return null;
                                }


                                const severity =
                                    getSeverity(item);


                                const color =
                                    getSeverityColor(item);


                                const isAnomaly =
                                    severity !== "NORMAL";


                                return (

                                    <CircleMarker
                                        key={
                                            `${lat}-${lon}-${index}`
                                        }

                                        center={[
                                            lat,
                                            lon
                                        ]}

                                        radius={
                                            severity === "EXTREME"
                                                ? 8
                                                : severity === "HIGH"
                                                    ? 7
                                                    : isAnomaly
                                                        ? 6
                                                        : 4
                                        }

                                        pathOptions={{
                                            color,
                                            fillColor: color,
                                            fillOpacity:
                                                isAnomaly
                                                    ? 0.9
                                                    : 0.65,
                                            weight:
                                                isAnomaly
                                                    ? 2
                                                    : 1
                                        }}
                                    >

                                        <Popup>

                                            <div className="map-popup">

                                                <div className="popup-title">

                                                    <MapPin
                                                        size={16}
                                                    />

                                                    Ocean Observation

                                                </div>


                                                <div className="popup-row">

                                                    <span>
                                                        Latitude
                                                    </span>

                                                    <strong>
                                                        {lat.toFixed(4)}
                                                    </strong>

                                                </div>


                                                <div className="popup-row">

                                                    <span>
                                                        Longitude
                                                    </span>

                                                    <strong>
                                                        {lon.toFixed(4)}
                                                    </strong>

                                                </div>


                                                <div className="popup-row">

                                                    <span>
                                                        SST
                                                    </span>

                                                    <strong>

                                                        {safeNumber(
                                                            item.sst
                                                        ) !== null
                                                            ? `${safeNumber(
                                                                item.sst
                                                            ).toFixed(2)} °C`
                                                            : "N/A"}

                                                    </strong>

                                                </div>


                                                <div className="popup-row">

                                                    <span>
                                                        Wave Height
                                                    </span>

                                                    <strong>

                                                        {safeNumber(
                                                            item.wave_height
                                                        ) !== null
                                                            ? `${safeNumber(
                                                                item.wave_height
                                                            ).toFixed(2)} m`
                                                            : "N/A"}

                                                    </strong>

                                                </div>


                                                <div className="popup-row">

                                                    <span>
                                                        Current Speed
                                                    </span>

                                                    <strong>

                                                        {safeNumber(
                                                            item.current_speed
                                                        ) !== null
                                                            ? safeNumber(
                                                                item.current_speed
                                                            ).toFixed(2)
                                                            : "N/A"}

                                                    </strong>

                                                </div>


                                                <div className="popup-row">

                                                    <span>
                                                        SST Anomaly
                                                    </span>

                                                    <strong>

                                                        {safeNumber(
                                                            item.sst_anomaly
                                                        ) !== null
                                                            ? safeNumber(
                                                                item.sst_anomaly
                                                            ).toFixed(2)
                                                            : "N/A"}

                                                    </strong>

                                                </div>


                                                <div className="popup-row">

                                                    <span>
                                                        Status
                                                    </span>

                                                    <strong
                                                        className={
                                                            `severity-${severity.toLowerCase()}`
                                                        }
                                                    >
                                                        {severity}
                                                    </strong>

                                                </div>


                                                <div className="popup-time">

                                                    <Clock
                                                        size={13}
                                                    />

                                                    {formatTime(
                                                        item.time
                                                    )}

                                                </div>

                                            </div>

                                        </Popup>

                                    </CircleMarker>
                                );

                            }
                        )}

                    </MapContainer>


                    {/* ==================================================
                        LEGEND
                    ================================================== */}

                    <div className="map-legend">

                        <div className="legend-title">
                            Observation status
                        </div>


                        <div className="legend-item">

                            <span className="legend-normal"></span>

                            Normal

                        </div>


                        <div className="legend-item">

                            <span className="legend-anomaly"></span>

                            Anomaly

                        </div>


                        <div className="legend-item">

                            <span className="legend-high"></span>

                            High

                        </div>


                        <div className="legend-item">

                            <span className="legend-extreme"></span>

                            Extreme

                        </div>

                    </div>


                    {/* ==================================================
                        LOADING
                    ================================================== */}

                    {loading && (

                        <div className="map-loading">

                            <RefreshCw
                                size={20}
                                className="spinning"
                            />

                            Loading ocean observations...

                        </div>

                    )}


                    {/* ==================================================
                        EMPTY
                    ================================================== */}

                    {!loading &&
                        data.length === 0 &&
                        !error && (

                            <div className="map-empty">

                                <Waves size={32} />

                                <strong>
                                    No ocean observations found
                                </strong>

                                <span>
                                    The backend returned no map observations.
                                </span>

                            </div>
                        )}

                </div>

            </div>


            {/* ==================================================
                FOOTER
            ================================================== */}

            <div className="map-footer-info">

                <div>

                    <Waves size={17} />

                    Data source connected to
                    Ocean Intelligence backend

                </div>

                <span>
                    Refresh interval: 30 seconds
                </span>

            </div>

        </div>
    );
};


export default OceanMap;