import React, {
    useCallback,
    useEffect,
    useMemo,
    useState
} from "react";

import {
    RefreshCw,
    Database,
    Search,
    Filter,
    Download,
    Waves,
    MapPin,
    Clock,
    Wind,
    Droplets,
    Activity,
    AlertTriangle
} from "lucide-react";

import "./ocean-data.css";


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
// FORMAT NUMBER
// ============================================================

const formatNumber = (
    value,
    decimals = 2
) => {

    const number = safeNumber(value);

    if (number === null) {
        return "--";
    }

    return number.toFixed(decimals);
};


// ============================================================
// FORMAT TIME
// ============================================================

const formatTime = (value) => {

    if (!value) {
        return "--";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return String(value);
    }

    return date.toLocaleString();
};


// ============================================================
// OCEAN DATA
// ============================================================

const OceanData = () => {

    const [data, setData] = useState([]);

    const [loading, setLoading] =
        useState(true);

    const [error, setError] =
        useState("");

    const [lastUpdated, setLastUpdated] =
        useState(null);

    const [search, setSearch] =
        useState("");

    const [limit, setLimit] =
        useState(100);

    const [showFilters, setShowFilters] =
        useState(false);

    const [autoRefresh, setAutoRefresh] =
        useState(false);


    const [filters, setFilters] = useState({
        latitude: "",
        longitude: "",
        start_time: "",
        end_time: ""
    });


    // ========================================================
    // FETCH DATA
    // ========================================================

    const fetchOceanData = useCallback(
        async () => {

            try {

                setLoading(true);

                setError("");


                const token = getToken();


                if (!token) {

                    setError(
                        "Authentication token not found. Please login again."
                    );

                    return;
                }


                const params =
                    new URLSearchParams();


                params.append(
                    "limit",
                    limit
                );


                if (filters.latitude) {

                    params.append(
                        "latitude",
                        filters.latitude
                    );
                }


                if (filters.longitude) {

                    params.append(
                        "longitude",
                        filters.longitude
                    );
                }


                if (filters.start_time) {

                    params.append(
                        "start_time",
                        filters.start_time
                    );
                }


                if (filters.end_time) {

                    params.append(
                        "end_time",
                        filters.end_time
                    );
                }


                const response =
                    await fetch(
                        `${API_URL}/api/ocean/data?${params.toString()}`,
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

                    throw new Error(
                        "Your session has expired. Please login again."
                    );
                }


                if (response.status === 403) {

                    throw new Error(
                        "You do not have permission to view ocean data."
                    );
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


                const cleanData =
                    Array.isArray(result.data)
                        ? result.data
                        : [];


                setData(cleanData);

                setLastUpdated(
                    new Date()
                );

            } catch (err) {

                console.error(
                    "Ocean data error:",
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
        [
            filters,
            limit
        ]
    );


    // ========================================================
    // INITIAL LOAD
    // ========================================================

    useEffect(() => {

        fetchOceanData();

    }, [fetchOceanData]);


    // ========================================================
    // AUTO REFRESH
    // ========================================================

    useEffect(() => {

        if (!autoRefresh) {
            return;
        }


        const interval =
            setInterval(() => {

                fetchOceanData();

            }, 30000);


        return () => {

            clearInterval(interval);

        };

    }, [
        autoRefresh,
        fetchOceanData
    ]);


    // ========================================================
    // SEARCH
    // ========================================================

    const filteredData = useMemo(() => {

        if (!search.trim()) {
            return data;
        }


        const query =
            search.toLowerCase();


        return data.filter((item) => {

            return (

                String(
                    item.latitude ?? ""
                )
                    .toLowerCase()
                    .includes(query)

                ||

                String(
                    item.longitude ?? ""
                )
                    .toLowerCase()
                    .includes(query)

                ||

                String(
                    item.time ?? ""
                )
                    .toLowerCase()
                    .includes(query)

            );

        });

    }, [
        data,
        search
    ]);


    // ========================================================
    // SUMMARY
    // ========================================================

    const summary = useMemo(() => {

        const observations =
            data.length;


        const validSst =
            data.filter(
                item =>
                    safeNumber(item.sst) !== null
            );


        const averageSst =
            validSst.length > 0
                ? validSst.reduce(
                    (
                        total,
                        item
                    ) =>
                        total +
                        Number(item.sst),
                    0
                ) / validSst.length
                : null;


        const validSalinity =
            data.filter(
                item =>
                    safeNumber(
                        item.salinity
                    ) !== null
            );


        const averageSalinity =
            validSalinity.length > 0
                ? validSalinity.reduce(
                    (
                        total,
                        item
                    ) =>
                        total +
                        Number(
                            item.salinity
                        ),
                    0
                ) / validSalinity.length
                : null;


        const anomalies =
            data.filter(
                item =>
                    safeNumber(
                        item.sst_anomaly
                    ) !== null &&
                    Number(
                        item.sst_anomaly
                    ) !== 0
            ).length;


        return {
            observations,
            averageSst,
            averageSalinity,
            anomalies
        };

    }, [data]);


    // ========================================================
    // FILTER HANDLER
    // ========================================================

    const handleFilterChange = (
        e
    ) => {

        const {
            name,
            value
        } = e.target;


        setFilters(
            previous => ({
                ...previous,
                [name]: value
            })
        );

    };


    // ========================================================
    // CLEAR FILTERS
    // ========================================================

    const clearFilters = () => {

        setFilters({
            latitude: "",
            longitude: "",
            start_time: "",
            end_time: ""
        });

    };


    // ========================================================
    // CSV EXPORT
    // ========================================================

    const exportCSV = () => {

        if (
            filteredData.length === 0
        ) {
            return;
        }


        const headers = [
            "Time",
            "Latitude",
            "Longitude",
            "SST",
            "Ocean Temperature",
            "Wave Height",
            "Wave Period",
            "Wind Speed",
            "Current Speed",
            "Salinity",
            "Sea Surface Height",
            "SST Anomaly",
            "Data Quality"
        ];


        const rows =
            filteredData.map(
                item => [

                    item.time ?? "",

                    item.latitude ?? "",

                    item.longitude ?? "",

                    item.sst ?? "",

                    item.ocean_temperature ?? "",

                    item.wave_height ?? "",

                    item.wave_period ?? "",

                    item.wind_speed ?? "",

                    item.current_speed ?? "",

                    item.salinity ?? "",

                    item.sea_surface_height ?? "",

                    item.sst_anomaly ?? "",

                    item.data_quality_level ?? ""

                ]
            );


        const csv = [
            headers,
            ...rows
        ]
            .map(
                row =>
                    row
                        .map(
                            value =>
                                `"${String(
                                    value
                                ).replace(
                                    /"/g,
                                    '""'
                                )}"`
                        )
                        .join(",")
            )
            .join("\n");


        const blob =
            new Blob(
                [csv],
                {
                    type:
                        "text/csv;charset=utf-8;"
                }
            );


        const url =
            URL.createObjectURL(
                blob
            );


        const link =
            document.createElement(
                "a"
            );


        link.href = url;

        link.download =
            "ocean-observations.csv";

        link.click();


        URL.revokeObjectURL(
            url
        );

    };


    return (

        <div className="ocean-data-page">


            {/* ==================================================
                PAGE HEADER
            ================================================== */}

            <div className="ocean-data-header">

                <div>

                    <div className="ocean-data-eyebrow">
                        OCEAN INTELLIGENCE
                    </div>

                    <h1>
                        Ocean Data
                    </h1>

                    <p>
                        Explore SST, wave, current,
                        wind, salinity, and other
                        ocean observations.
                    </p>

                </div>


                <div className="ocean-data-header-actions">

                    <div className="data-live-status">

                        <span className="live-dot"></span>

                        Live Data

                    </div>


                    <button
                        className="data-refresh-button"
                        onClick={
                            fetchOceanData
                        }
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
                SUMMARY CARDS
            ================================================== */}

            <div className="data-summary-grid">


                <div className="data-summary-card">

                    <div className="summary-icon purple">

                        <Database
                            size={20}
                        />

                    </div>

                    <div>

                        <span>
                            Observations
                        </span>

                        <strong>
                            {summary.observations.toLocaleString()}
                        </strong>

                    </div>

                </div>


                <div className="data-summary-card">

                    <div className="summary-icon teal">

                        <Waves
                            size={20}
                        />

                    </div>

                    <div>

                        <span>
                            Avg. SST
                        </span>

                        <strong>
                            {summary.averageSst !== null
                                ? `${summary.averageSst.toFixed(2)} °C`
                                : "--"}
                        </strong>

                    </div>

                </div>


                <div className="data-summary-card">

                    <div className="summary-icon blue">

                        <Droplets
                            size={20}
                        />

                    </div>

                    <div>

                        <span>
                            Avg. Salinity
                        </span>

                        <strong>
                            {summary.averageSalinity !== null
                                ? summary.averageSalinity.toFixed(2)
                                : "--"}
                        </strong>

                    </div>

                </div>


                <div className="data-summary-card">

                    <div className="summary-icon orange">

                        <Activity
                            size={20}
                        />

                    </div>

                    <div>

                        <span>
                            SST Anomalies
                        </span>

                        <strong>
                            {summary.anomalies.toLocaleString()}
                        </strong>

                    </div>

                </div>

            </div>


            {/* ==================================================
                TOOLBAR
            ================================================== */}

            <div className="ocean-data-toolbar">


                <div className="data-search">

                    <Search
                        size={17}
                    />

                    <input
                        type="text"
                        placeholder="Search latitude, longitude or time..."
                        value={search}
                        onChange={
                            e =>
                                setSearch(
                                    e.target.value
                                )
                        }
                    />

                </div>


                <div className="toolbar-actions">


                    <button
                        className={
                            `toolbar-button ${
                                showFilters
                                    ? "active"
                                    : ""
                            }`
                        }
                        onClick={() =>
                            setShowFilters(
                                previous =>
                                    !previous
                            )
                        }
                    >

                        <Filter
                            size={16}
                        />

                        Filters

                    </button>


                    <select
                        className="limit-select"
                        value={limit}
                        onChange={
                            e =>
                                setLimit(
                                    Number(
                                        e.target.value
                                    )
                                )
                        }
                    >

                        <option value={50}>
                            50 rows
                        </option>

                        <option value={100}>
                            100 rows
                        </option>

                        <option value={250}>
                            250 rows
                        </option>

                        <option value={500}>
                            500 rows
                        </option>

                    </select>


                    <button
                        className="toolbar-button"
                        onClick={exportCSV}
                    >

                        <Download
                            size={16}
                        />

                        Export

                    </button>


                </div>

            </div>


            {/* ==================================================
                FILTER PANEL
            ================================================== */}

            {showFilters && (

                <div className="filter-panel">


                    <div className="filter-field">

                        <label>
                            Latitude
                        </label>

                        <input
                            type="number"
                            step="any"
                            name="latitude"
                            placeholder="e.g. 10.25"
                            value={
                                filters.latitude
                            }
                            onChange={
                                handleFilterChange
                            }
                        />

                    </div>


                    <div className="filter-field">

                        <label>
                            Longitude
                        </label>

                        <input
                            type="number"
                            step="any"
                            name="longitude"
                            placeholder="e.g. 70.50"
                            value={
                                filters.longitude
                            }
                            onChange={
                                handleFilterChange
                            }
                        />

                    </div>


                    <div className="filter-field">

                        <label>
                            Start Time
                        </label>

                        <input
                            type="datetime-local"
                            name="start_time"
                            value={
                                filters.start_time
                            }
                            onChange={
                                handleFilterChange
                            }
                        />

                    </div>


                    <div className="filter-field">

                        <label>
                            End Time
                        </label>

                        <input
                            type="datetime-local"
                            name="end_time"
                            value={
                                filters.end_time
                            }
                            onChange={
                                handleFilterChange
                            }
                        />

                    </div>


                    <button
                        className="clear-filter-button"
                        onClick={
                            clearFilters
                        }
                    >
                        Clear
                    </button>

                </div>

            )}


            {/* ==================================================
                DATA TABLE CARD
            ================================================== */}

            <div className="ocean-data-card">


                <div className="data-card-header">

                    <div>

                        <h2>
                            Ocean Observations
                        </h2>

                        <p>
                            Detailed measurements from
                            connected ocean data sources
                        </p>

                    </div>


                    <div className="data-card-meta">

                        {lastUpdated && (

                            <span>

                                <Clock
                                    size={14}
                                />

                                Updated{" "}
                                {lastUpdated.toLocaleTimeString()}

                            </span>

                        )}

                        <span>

                            {filteredData.length}
                            {" "}records

                        </span>

                    </div>

                </div>


                {/* ==================================================
                    ERROR
                ================================================== */}

                {error && (

                    <div className="data-error">

                        <AlertTriangle
                            size={18}
                        />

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
                    TABLE
                ================================================== */}

                <div className="table-wrapper">

                    <table className="ocean-data-table">

                        <thead>

                            <tr>

                                <th>
                                    Time
                                </th>

                                <th>
                                    Location
                                </th>

                                <th>
                                    SST
                                </th>

                                <th>
                                    Ocean Temp.
                                </th>

                                <th>
                                    Wave Height
                                </th>

                                <th>
                                    Wave Period
                                </th>

                                <th>
                                    Wind Speed
                                </th>

                                <th>
                                    Current Speed
                                </th>

                                <th>
                                    Salinity
                                </th>

                                <th>
                                    Sea Surface Height
                                </th>

                                <th>
                                    SST Anomaly
                                </th>

                                <th>
                                    Quality
                                </th>

                            </tr>

                        </thead>


                        <tbody>

                            {loading ? (

                                <tr>

                                    <td
                                        colSpan="12"
                                        className="table-loading"
                                    >

                                        <RefreshCw
                                            size={22}
                                            className="spinning"
                                        />

                                        Loading ocean observations...

                                    </td>

                                </tr>

                            ) : filteredData.length === 0 ? (

                                <tr>

                                    <td
                                        colSpan="12"
                                        className="table-empty"
                                    >

                                        <Database
                                            size={30}
                                        />

                                        <strong>
                                            No ocean data found
                                        </strong>

                                        <span>
                                            Try changing your filters
                                            or refresh the data.
                                        </span>

                                    </td>

                                </tr>

                            ) : (

                                filteredData.map(
                                    (item, index) => (

                                        <tr
                                            key={
                                                `${item.time}-${item.latitude}-${item.longitude}-${index}`
                                            }
                                        >


                                            <td>

                                                <div className="time-cell">

                                                    <Clock
                                                        size={14}
                                                    />

                                                    {formatTime(
                                                        item.time
                                                    )}

                                                </div>

                                            </td>


                                            <td>

                                                <div className="location-cell">

                                                    <MapPin
                                                        size={15}
                                                    />

                                                    <div>

                                                        <strong>
                                                            {formatNumber(
                                                                item.latitude,
                                                                3
                                                            )}
                                                        </strong>

                                                        <span>
                                                            {formatNumber(
                                                                item.longitude,
                                                                3
                                                            )}
                                                        </span>

                                                    </div>

                                                </div>

                                            </td>


                                            <td>

                                                <strong className="primary-value">

                                                    {formatNumber(
                                                        item.sst
                                                    )}

                                                    <small>
                                                        °C
                                                    </small>

                                                </strong>

                                            </td>


                                            <td>

                                                {formatNumber(
                                                    item.ocean_temperature
                                                )}

                                                <small>
                                                    °C
                                                </small>

                                            </td>


                                            <td>

                                                {formatNumber(
                                                    item.wave_height
                                                )}

                                                <small>
                                                    m
                                                </small>

                                            </td>


                                            <td>

                                                {formatNumber(
                                                    item.wave_period
                                                )}

                                                <small>
                                                    s
                                                </small>

                                            </td>


                                            <td>

                                                <div className="measurement-cell">

                                                    <Wind
                                                        size={14}
                                                    />

                                                    {formatNumber(
                                                        item.wind_speed
                                                    )}

                                                </div>

                                            </td>


                                            <td>

                                                <div className="measurement-cell">

                                                    <Activity
                                                        size={14}
                                                    />

                                                    {formatNumber(
                                                        item.current_speed
                                                    )}

                                                </div>

                                            </td>


                                            <td>

                                                {formatNumber(
                                                    item.salinity
                                                )}

                                            </td>


                                            <td>

                                                {formatNumber(
                                                    item.sea_surface_height
                                                )}

                                            </td>


                                            <td>

                                                <span
                                                    className={
                                                        `anomaly-value ${
                                                            safeNumber(
                                                                item.sst_anomaly
                                                            ) !== null &&
                                                            Number(
                                                                item.sst_anomaly
                                                            ) !== 0
                                                                ? "detected"
                                                                : ""
                                                        }`
                                                    }
                                                >

                                                    {formatNumber(
                                                        item.sst_anomaly
                                                    )}

                                                </span>

                                            </td>


                                            <td>

                                                <span
                                                    className={
                                                        `quality-badge ${
                                                            String(
                                                                item.data_quality_level ||
                                                                ""
                                                            ).toLowerCase()
                                                        }`
                                                    }
                                                >

                                                    {item.data_quality_level ||
                                                        "--"}

                                                </span>

                                            </td>

                                        </tr>

                                    )
                                )

                            )}

                        </tbody>

                    </table>

                </div>


                {/* ==================================================
                    TABLE FOOTER
                ================================================== */}

                {!loading &&
                    filteredData.length > 0 && (

                        <div className="table-footer">

                            <span>

                                Showing{" "}
                                <strong>
                                    {filteredData.length}
                                </strong>
                                {" "}observations

                            </span>


                            <span>

                                Source: Ocean Intelligence backend

                            </span>

                        </div>

                    )}

            </div>


            {/* ==================================================
                AUTO REFRESH
            ================================================== */}

            <div className="data-footer-info">

                <label>

                    <input
                        type="checkbox"
                        checked={autoRefresh}
                        onChange={
                            e =>
                                setAutoRefresh(
                                    e.target.checked
                                )
                        }
                    />

                    Auto refresh every 30 seconds

                </label>


                <span>

                    <Waves
                        size={16}
                    />

                    Connected to Flask ocean API

                </span>

            </div>

        </div>
    );
};


export default OceanData;