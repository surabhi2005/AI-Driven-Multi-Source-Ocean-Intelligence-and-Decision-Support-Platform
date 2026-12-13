import React, {
    useCallback,
    useEffect,
    useMemo,
    useState
} from "react";

import {
    Activity,
    AlertTriangle,
    Brain,
    Clock,
    RefreshCw,
    Search,
    Target,
    TrendingUp
} from "lucide-react";

import "./predictions.css";


const API_BASE =
    process.env.REACT_APP_API_URL ||
    "http://localhost:5000";


const Predictions = () => {

    // ============================================================
    // STATE
    // ============================================================

    const [predictions, setPredictions] = useState([]);

    const [summary, setSummary] = useState({
        total_predictions: 0,
        average_confidence: 0,
        forecast_horizon: "--",
        model_accuracy: 0
    });

    const [performance, setPerformance] = useState({
        mae: 0,
        rmse: 0,
        r2: 0
    });

    const [loading, setLoading] = useState(true);

    const [refreshing, setRefreshing] =
        useState(false);

    const [error, setError] =
        useState("");

    const [search, setSearch] =
        useState("");

    const [variableFilter, setVariableFilter] =
        useState("ALL");


    // ============================================================
    // TOKEN
    // ============================================================

    const getToken = () => {

        return localStorage.getItem("access_token");

    };


    // ============================================================
    // API HELPER
    // ============================================================

    const apiRequest = async (url) => {

        const token = getToken();

        if (!token) {

            throw new Error(
                "Authentication token not found. Please login again."
            );

        }


        const response = await fetch(
            `${API_BASE}${url}`,
            {
                method: "GET",

                headers: {
                    "Content-Type":
                        "application/json",

                    "Authorization":
                        `Bearer ${token}`
                }
            }
        );


        if (!response.ok) {

            let message =
                `Server error: ${response.status}`;

            try {

                const errorData =
                    await response.json();

                message =
                    errorData?.message ||
                    errorData?.msg ||
                    message;

            } catch {
                // Ignore JSON parsing error
            }

            if (response.status === 401 || response.status === 422) {
                localStorage.removeItem("access_token");
                localStorage.removeItem("token");
                localStorage.removeItem("jwt");
                localStorage.removeItem("jwt_token");
                localStorage.removeItem("user");

                message =
                    "Your session is invalid or expired. Please log in again.";
            }

            throw new Error(message);

        }


        return response.json();

    };


    // ============================================================
    // FETCH PREDICTIONS
    // ============================================================

    const fetchPredictions =
        useCallback(async () => {

            try {

                const result =
                    await apiRequest(
                        "/api/predictions/?limit=500"
                    );


                if (!result.success) {

                    throw new Error(
                        result.message ||
                        "Unable to load prediction data."
                    );

                }


                setPredictions(
                    Array.isArray(result.predictions)
                        ? result.predictions
                        : Array.isArray(result.data)
                            ? result.data
                            : []
                );


            } catch (err) {

                console.error(
                    "Prediction API error:",
                    err
                );

                setError(
                    err.message ||
                    "Failed to fetch prediction data."
                );

            }

        }, []);


    // ============================================================
    // FETCH SUMMARY + PERFORMANCE
    // ============================================================
    //
    // IMPORTANT:
    // Your Flask backend has:
    //
    // /api/predictions/summary
    //
    // It returns:
    // total_predictions
    // average_confidence
    // forecast_horizon
    // model_accuracy
    // mae
    // rmse
    // r2_score
    //
    // There is NO /api/predictions/performance route
    // in your current predictions.py.
    //
    // ============================================================

    const fetchSummary =
        useCallback(async () => {

            try {

                const result =
                    await apiRequest(
                        "/api/predictions/summary"
                    );


                if (!result.success) {

                    throw new Error(
                        result.message ||
                        "Unable to load prediction summary."
                    );

                }


                // ------------------------------------------------
                // SUMMARY CARDS
                // ------------------------------------------------

                setSummary({

                    total_predictions:
                        Number(
                            result.total_predictions ?? 0
                        ),

                    average_confidence:
                        Number(
                            result.average_confidence ?? 0
                        ),

                    forecast_horizon:
                        result.forecast_horizon ||
                        "--",

                    model_accuracy:
                        Number(
                            result.model_accuracy ?? 0
                        )

                });


                // ------------------------------------------------
                // MODEL PERFORMANCE
                // ------------------------------------------------
                //
                // Backend returns r2_score, not r2.
                //
                // ------------------------------------------------

                setPerformance({

                    mae:
                        Number(
                            result.mae ?? 0
                        ),

                    rmse:
                        Number(
                            result.rmse ?? 0
                        ),

                    r2:
                        Number(
                            result.r2_score ?? 0
                        )

                });


                // ------------------------------------------------
                // DEBUG INFORMATION
                // ------------------------------------------------

                console.log(
                    "Prediction Summary:",
                    result
                );

                console.log(
                    "Model Performance:",
                    {
                        mae: result.mae,
                        rmse: result.rmse,
                        r2_score: result.r2_score,
                        model_accuracy:
                            result.model_accuracy
                    }
                );


            } catch (err) {

                console.error(
                    "Prediction summary error:",
                    err
                );

                setError(
                    err.message ||
                    "Failed to fetch prediction summary."
                );

            }

        }, []);


    // ============================================================
    // INITIAL LOAD
    // ============================================================

    useEffect(() => {

        const loadData = async () => {

            setLoading(true);

            setError("");

            await Promise.all([
                fetchPredictions(),
                fetchSummary()
            ]);

            setLoading(false);

        };


        loadData();

    }, [
        fetchPredictions,
        fetchSummary
    ]);


    // ============================================================
    // REFRESH
    // ============================================================

    const handleRefresh = async () => {

        setRefreshing(true);

        setError("");

        await Promise.all([
            fetchPredictions(),
            fetchSummary()
        ]);

        setRefreshing(false);

    };


    // ============================================================
    // FILTER
    // ============================================================

    const filteredPredictions =
        useMemo(() => {

            return predictions.filter(
                (item) => {

                    const variable =
                        String(
                            item.variable ||
                            item.parameter ||
                            item.target ||
                            ""
                        ).toLowerCase();


                    const location =
                        `${item.latitude || ""} ${item.longitude || ""}`
                            .toLowerCase();


                    const searchText =
                        search
                            .toLowerCase()
                            .trim();


                    const matchesSearch =
                        !searchText ||
                        variable.includes(
                            searchText
                        ) ||
                        location.includes(
                            searchText
                        );


                    const matchesVariable =
                        variableFilter === "ALL" ||
                        variable ===
                            variableFilter.toLowerCase();


                    return (
                        matchesSearch &&
                        matchesVariable
                    );

                }
            );

        }, [
            predictions,
            search,
            variableFilter
        ]);


    // ============================================================
    // DATE FORMAT
    // ============================================================

    const formatDate = (value) => {

        if (!value) {
            return "--";
        }


        const date =
            new Date(value);


        if (
            Number.isNaN(
                date.getTime()
            )
        ) {

            return String(value);

        }


        return date.toLocaleString(
            "en-IN",
            {
                dateStyle: "medium",
                timeStyle: "short"
            }
        );

    };


    // ============================================================
    // CONFIDENCE CLASS
    // ============================================================

    const getConfidenceClass =
        (value) => {

            const confidence =
                Number(value);


            if (confidence >= 0.8) {
                return "confidence-high";
            }


            if (confidence >= 0.6) {
                return "confidence-medium";
            }


            return "confidence-low";

        };


    // ============================================================
    // RENDER
    // ============================================================

    return (

        <div className="predictions-page">


            {/* =================================================
                HEADER
            ================================================= */}

            <div className="predictions-header">

                <div>

                    <div className="page-eyebrow">
                        OCEAN INTELLIGENCE
                    </div>

                    <h1>
                        Predictions
                    </h1>

                    <p>
                        View ocean forecasts,
                        prediction horizons,
                        confidence, and model
                        performance.
                    </p>

                </div>


                <div className="predictions-header-actions">

                    <div className="live-data-badge">

                        <span className="live-dot"></span>

                        Live Data

                    </div>


                    <button
                        className="refresh-btn"
                        onClick={
                            handleRefresh
                        }
                        disabled={
                            refreshing
                        }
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

            <div className="prediction-summary-grid">


                {/* TOTAL PREDICTIONS */}

                <div className="prediction-summary-card">

                    <div className="prediction-icon icon-blue">

                        <Brain size={22} />

                    </div>

                    <div>

                        <span>
                            Total Predictions
                        </span>

                        <strong>
                            {Number(
                                summary.total_predictions
                            ).toLocaleString()}
                        </strong>

                        <small>
                            Generated forecasts
                        </small>

                    </div>

                </div>


                {/* CONFIDENCE */}

                <div className="prediction-summary-card">

                    <div className="prediction-icon icon-teal">

                        <Target size={22} />

                    </div>

                    <div>

                        <span>
                            Confidence
                        </span>

                        <strong>
                            {Number(
                                summary.average_confidence
                            ).toFixed(1)}
                            %
                        </strong>

                        <small>
                            Average prediction confidence
                        </small>

                    </div>

                </div>


                {/* FORECAST HORIZON */}

                <div className="prediction-summary-card">

                    <div className="prediction-icon icon-orange">

                        <Clock size={22} />

                    </div>

                    <div>

                        <span>
                            Forecast Horizon
                        </span>

                        <strong>
                            {summary.forecast_horizon}
                        </strong>

                        <small>
                            Prediction period
                        </small>

                    </div>

                </div>


                {/* MODEL ACCURACY */}

                <div className="prediction-summary-card">

                    <div className="prediction-icon icon-purple">

                        <TrendingUp size={22} />

                    </div>

                    <div>

                        <span>
                            Model Accuracy
                        </span>

                        <strong>
                            {Number(
                                summary.model_accuracy
                            ).toFixed(1)}
                            %
                        </strong>

                        <small>
                            Overall model performance
                        </small>

                    </div>

                </div>

            </div>


            {/* =================================================
                ERROR
            ================================================= */}

            {error && (

                <div className="prediction-error">

                    <AlertTriangle
                        size={21}
                    />

                    <div>

                        <strong>
                            Unable to load prediction data
                        </strong>

                        <p>
                            {error}
                        </p>

                    </div>

                </div>

            )}


            {/* =================================================
                MODEL PERFORMANCE
            ================================================= */}

            <div className="performance-card">

                <div className="performance-header">

                    <div>

                        <h2>
                            Model Performance
                        </h2>

                        <p>
                            Evaluation metrics for
                            the active prediction model
                        </p>

                    </div>

                    <Activity
                        size={22}
                    />

                </div>


                <div className="performance-grid">


                    {/* MAE */}

                    <div className="performance-item">

                        <span>
                            MAE
                        </span>

                        <strong>
                            {Number(
                                performance.mae
                            ).toFixed(3)}
                        </strong>

                        <small>
                            Mean Absolute Error
                        </small>

                    </div>


                    {/* RMSE */}

                    <div className="performance-item">

                        <span>
                            RMSE
                        </span>

                        <strong>
                            {Number(
                                performance.rmse
                            ).toFixed(3)}
                        </strong>

                        <small>
                            Root Mean Square Error
                        </small>

                    </div>


                    {/* R2 */}

                    <div className="performance-item">

                        <span>
                            R² Score
                        </span>

                        <strong>
                            {Number(
                                performance.r2
                            ).toFixed(3)}
                        </strong>

                        <small>
                            Model fit
                        </small>

                    </div>

                </div>

            </div>


            {/* =================================================
                PREDICTIONS TABLE
            ================================================= */}

            <div className="prediction-data-card">


                <div className="data-card-header">

                    <div>

                        <h2>
                            Ocean Forecasts
                        </h2>

                        <p>
                            Predicted ocean conditions
                            and forecast values
                        </p>

                    </div>


                    <div className="record-count">

                        {loading
                            ? "Loading..."
                            : `${filteredPredictions.length} records`
                        }

                    </div>

                </div>


                {/* FILTERS */}

                <div className="prediction-filters">

                    <div className="search-box">

                        <Search size={18} />

                        <input
                            type="text"
                            placeholder="Search predictions..."
                            value={search}
                            onChange={(e) =>
                                setSearch(
                                    e.target.value
                                )
                            }
                        />

                    </div>


                    <select
                        className="prediction-select"
                        value={
                            variableFilter
                        }
                        onChange={(e) =>
                            setVariableFilter(
                                e.target.value
                            )
                        }
                    >

                        <option value="ALL">
                            All variables
                        </option>

                        <option value="sst">
                            Sea Surface Temperature
                        </option>

                        <option value="salinity">
                            Salinity
                        </option>

                        <option value="wave_height">
                            Wave Height
                        </option>

                        <option value="current_speed">
                            Current Speed
                        </option>

                    </select>

                </div>


                {/* TABLE */}

                <div className="prediction-table-wrapper">

                    {loading ? (

                        <div className="prediction-loading">

                            <RefreshCw
                                size={25}
                                className="spin"
                            />

                            <span>
                                Loading prediction data...
                            </span>

                        </div>

                    ) : filteredPredictions.length === 0 ? (

                        <div className="prediction-empty">

                            <Brain size={34} />

                            <h3>
                                No predictions found
                            </h3>

                            <p>
                                There are currently no
                                prediction records matching
                                your filters.
                            </p>

                        </div>

                    ) : (

                        <table className="prediction-table">

                            <thead>

                                <tr>

                                    <th>
                                        Forecast Time
                                    </th>

                                    <th>
                                        Location
                                    </th>

                                    <th>
                                        Variable
                                    </th>

                                    <th>
                                        Predicted Value
                                    </th>

                                    <th>
                                        Unit
                                    </th>

                                    <th>
                                        Confidence
                                    </th>

                                    <th>
                                        Model
                                    </th>

                                </tr>

                            </thead>


                            <tbody>

                                {filteredPredictions.map(
                                    (item) => (

                                        <tr
                                            key={
                                                item.id ||
                                                `${item.time}-${item.latitude}-${item.longitude}`
                                            }
                                        >

                                            <td>

                                                <div className="forecast-time">

                                                    <Clock
                                                        size={15}
                                                    />

                                                    {formatDate(
                                                        item.time ||
                                                        item.forecast_time ||
                                                        item.prediction_time
                                                    )}

                                                </div>

                                            </td>


                                            <td>

                                                <div className="prediction-location">

                                                    <strong>

                                                        {item.latitude !==
                                                        undefined
                                                            ? Number(
                                                                item.latitude
                                                            ).toFixed(4)
                                                            : "--"}

                                                    </strong>

                                                    <span>

                                                        {item.longitude !==
                                                        undefined
                                                            ? Number(
                                                                item.longitude
                                                            ).toFixed(4)
                                                            : "--"}

                                                    </span>

                                                </div>

                                            </td>


                                            <td>

                                                <span className="variable-badge">

                                                    {
                                                        item.variable ||
                                                        item.parameter ||
                                                        item.target ||
                                                        "SST"
                                                    }

                                                </span>

                                            </td>


                                            <td>

                                                <strong className="prediction-value">

                                                    {
                                                        item.predicted_value ??
                                                        item.sst_predicted ??
                                                        item.prediction ??
                                                        item.value ??
                                                        "--"
                                                    }

                                                </strong>

                                            </td>


                                            <td>

                                                {
                                                    item.unit ||
                                                    "°C"
                                                }

                                            </td>


                                            <td>

                                                <span
                                                    className={`confidence-badge ${getConfidenceClass(
                                                        item.confidence
                                                    )}`}
                                                >

                                                    {item.confidence !==
                                                    undefined &&
                                                    item.confidence !==
                                                    null
                                                        ? `${(
                                                            Number(
                                                                item.confidence
                                                            ) *
                                                            100
                                                        ).toFixed(1)}%`
                                                        : "--"}

                                                </span>

                                            </td>


                                            <td>

                                                <span className="model-name">

                                                    {
                                                        item.model ||
                                                        item.model_name ||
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


export default Predictions;