import React from "react";
import {
    CheckCircle2,
    Database,
    Radio,
    Clock3,
} from "lucide-react";

const DataQualityCard = () => {

    return (
        <div className="chart-card">

            <div className="chart-header">

                <div>
                    <span className="chart-label">
                        DATA QUALITY
                    </span>

                    <h3>96.8%</h3>

                    <p>
                        Overall data completeness
                    </p>
                </div>

                <div className="quality-icon">
                    <CheckCircle2 size={20} />
                </div>

            </div>


            <div className="quality-progress">

                <div
                    className="quality-progress-fill"
                    style={{
                        width: "96.8%",
                    }}
                />

            </div>


            <div className="quality-stats">

                <div>

                    <Database size={16} />

                    <span>
                        Observations
                    </span>

                    <strong>
                        1.13M
                    </strong>

                </div>

                <div>

                    <Radio size={16} />

                    <span>
                        Sources
                    </span>

                    <strong>
                        4 Active
                    </strong>

                </div>

                <div>

                    <Clock3 size={16} />

                    <span>
                        Updated
                    </span>

                    <strong>
                        2 min ago
                    </strong>

                </div>

            </div>

        </div>
    );
};

export default DataQualityCard;