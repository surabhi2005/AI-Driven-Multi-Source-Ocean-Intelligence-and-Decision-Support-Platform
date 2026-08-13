import React, { useEffect, useState } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import "./AnomalyDistribution.css";

const API_BASE =
    process.env.REACT_APP_API_URL ||
    "http://localhost:5000";

const AnomalyDistribution = () => {

    const [data, setData] = useState({
        total: 0,
        medium: 0,
        high: 0,
        extreme: 0,
    });

    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    const getToken = () => {
        return (
            localStorage.getItem("access_token") ||
            localStorage.getItem("token")
        );
    };


    const fetchAnomalySummary = async () => {

        try {

            setLoading(true);
            setError("");

            const token = getToken();

            if (!token) {
                throw new Error("Authentication token not found");
            }

            const response = await fetch(
                `${API_BASE}/api/anomalies/summary`,
                {
                    method: "GET",

                    headers: {
                        "Content-Type": "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                }
            );


            if (!response.ok) {

                const errorText =
                    await response.text();

                throw new Error(
                    `Failed to load anomaly summary (${response.status})`
                );
            }


            const result =
                await response.json();


            if (!result.success) {
                throw new Error(
                    "Backend returned an unsuccessful response"
                );
            }


            setData({
                total:
                    Number(result.total_anomalies) || 0,

                medium:
                    Number(result.severity?.medium) || 0,

                high:
                    Number(result.severity?.high) || 0,

                extreme:
                    Number(result.severity?.extreme) || 0,
            });

        } catch (err) {

            console.error(
                "Anomaly summary error:",
                err
            );

            setError(
                err.message ||
                "Unable to load anomaly data"
            );

        } finally {

            setLoading(false);
        }
    };


    useEffect(() => {

        fetchAnomalySummary();

    }, []);


    /*
     * IMPORTANT
     *
     * Percentages are calculated from
     * the values received from Flask.
     */

    const total = data.total;

    const mediumPercentage =
        total > 0
            ? (data.medium / total) * 100
            : 0;

    const highPercentage =
        total > 0
            ? (data.high / total) * 100
            : 0;

    const extremePercentage =
        total > 0
            ? (data.extreme / total) * 100
            : 0;


    const formatNumber = (value) => {

        return Number(value || 0)
            .toLocaleString();
    };


    const retry = () => {

        fetchAnomalySummary();

    };


    if (loading) {

        return (
            <div className="marine-anomaly-v2">

                <div className="marine-anomaly-loading">

                    <RefreshCw
                        size={20}
                        className="marine-anomaly-spinner"
                    />

                    <span>
                        Loading anomaly distribution...
                    </span>

                </div>

            </div>
        );
    }


    if (error) {

        return (
            <div className="marine-anomaly-v2">

                <div className="marine-anomaly-error">

                    <AlertTriangle size={22} />

                    <div>

                        <strong>
                            Unable to load anomaly data
                        </strong>

                        <span>
                            {error}
                        </span>

                    </div>

                    <button onClick={retry}>
                        Retry
                    </button>

                </div>

            </div>
        );
    }


    return (
        <div className="marine-anomaly-v2">

            {/* =========================================
                HEADER
            ========================================== */}

            <div className="marine-anomaly-v2-header">

                <div>

                    <div className="marine-anomaly-v2-title">
                        ANOMALY DISTRIBUTION
                    </div>

                    <div className="marine-anomaly-v2-total">
                        {formatNumber(total)}
                    </div>

                    <div className="marine-anomaly-v2-subtitle">
                        Validated anomalies
                    </div>

                </div>


                <div className="marine-anomaly-v2-icon">

                    <AlertTriangle size={22} />

                </div>

            </div>


            {/* =========================================
                MEDIUM
            ========================================== */}

            <div className="marine-anomaly-v2-item">

                <div className="marine-anomaly-v2-item-header">

                    <div className="marine-anomaly-v2-name">

                        <span
                            className="marine-anomaly-v2-dot medium"
                        />

                        Medium

                    </div>

                    <div className="marine-anomaly-v2-count">

                        {formatNumber(data.medium)}

                    </div>

                </div>


                <div className="marine-anomaly-v2-bar">

                    <div
                        className="marine-anomaly-v2-fill medium"
                        style={{
                            width:
                                `${mediumPercentage}%`,
                        }}
                    />

                </div>


                <div className="marine-anomaly-v2-bottom">

                    <span>
                        {mediumPercentage.toFixed(1)}%
                    </span>

                    <span>
                        of anomalies
                    </span>

                </div>

            </div>


            {/* =========================================
                HIGH
            ========================================== */}

            <div className="marine-anomaly-v2-item">

                <div className="marine-anomaly-v2-item-header">

                    <div className="marine-anomaly-v2-name">

                        <span
                            className="marine-anomaly-v2-dot high"
                        />

                        High

                    </div>

                    <div className="marine-anomaly-v2-count">

                        {formatNumber(data.high)}

                    </div>

                </div>


                <div className="marine-anomaly-v2-bar">

                    <div
                        className="marine-anomaly-v2-fill high"
                        style={{
                            width:
                                `${highPercentage}%`,
                        }}
                    />

                </div>


                <div className="marine-anomaly-v2-bottom">

                    <span>
                        {highPercentage.toFixed(1)}%
                    </span>

                    <span>
                        of anomalies
                    </span>

                </div>

            </div>


            {/* =========================================
                EXTREME
            ========================================== */}

            <div className="marine-anomaly-v2-item">

                <div className="marine-anomaly-v2-item-header">

                    <div className="marine-anomaly-v2-name">

                        <span
                            className="marine-anomaly-v2-dot extreme"
                        />

                        Extreme

                    </div>

                    <div className="marine-anomaly-v2-count">

                        {formatNumber(data.extreme)}

                    </div>

                </div>


                <div className="marine-anomaly-v2-bar">

                    <div
                        className="marine-anomaly-v2-fill extreme"
                        style={{
                            width:
                                `${extremePercentage}%`,
                        }}
                    />

                </div>


                <div className="marine-anomaly-v2-bottom">

                    <span>
                        {extremePercentage.toFixed(1)}%
                    </span>

                    <span>
                        of anomalies
                    </span>

                </div>

            </div>

        </div>
    );
};

export default AnomalyDistribution;