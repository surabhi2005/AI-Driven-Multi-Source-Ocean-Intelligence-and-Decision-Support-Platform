import React from "react";
import { Waves } from "lucide-react";

const OceanTrendChart = ({ latestSst }) => {

    const temperature =
        latestSst !== null &&
        latestSst !== undefined &&
        !Number.isNaN(Number(latestSst))
            ? Number(latestSst)
            : null;

    return (
        <div className="ocean-trend-card">

            {/* Header */}

            <div className="ocean-trend-header">

                <div>

                    <div className="ocean-trend-label">
                        SEA SURFACE TEMPERATURE
                    </div>

                    <div className="ocean-trend-value">
                        {temperature !== null
                            ? `${temperature.toFixed(1)}°C`
                            : "--"
                        }
                    </div>

                    <div className="ocean-trend-subtitle">
                        Current ocean temperature
                    </div>

                </div>


                <div className="ocean-trend-live">

                    <span className="ocean-trend-live-dot"></span>

                    LIVE

                </div>

            </div>


            {/* Chart Area */}

            <div className="ocean-trend-chart">

                {temperature !== null ? (

                    <div className="temperature-chart">

                        <div className="temperature-icon">
                            <Waves size={24} />
                        </div>

                        <div className="temperature-current">

                            <span>
                                Latest observation
                            </span>

                            <strong>
                                {temperature.toFixed(1)}°C
                            </strong>

                        </div>

                    </div>

                ) : (

                    <div className="temperature-empty">

                        No ocean temperature data available

                    </div>

                )}

            </div>

        </div>
    );
};

export default OceanTrendChart;