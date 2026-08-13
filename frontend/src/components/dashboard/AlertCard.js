import React from "react";

import {
    AlertTriangle,
    ShieldAlert,
    Flame,
    Info,
    CheckCircle2,
} from "lucide-react";


const alertIcons = {
    warning: AlertTriangle,
    high: ShieldAlert,
    extreme: Flame,
    info: Info,
    success: CheckCircle2,
};


const AlertCard = ({
    title = "Ocean Alert",
    message,
    severity = "warning",
    timestamp,
    location,
}) => {

    const Icon =
        alertIcons[severity] || AlertTriangle;


    return (
        <div className={`alert-card ${severity}`}>

            {/* Icon */}

            <div className={`alert-icon ${severity}`}>

                <Icon size={20} />

            </div>


            {/* Content */}

            <div className="alert-content">

                <div className="alert-header">

                    <span className="alert-title">
                        {title}
                    </span>

                    <span className={`alert-severity ${severity}`}>
                        {severity.toUpperCase()}
                    </span>

                </div>


                {message && (
                    <p className="alert-message">
                        {message}
                    </p>
                )}


                <div className="alert-meta">

                    {location && (
                        <span>
                            📍 {location}
                        </span>
                    )}

                    {timestamp && (
                        <span>
                            {timestamp}
                        </span>
                    )}

                </div>

            </div>

        </div>
    );
};


export default AlertCard;