import React from "react";
import {
    Database,
    Radio,
    AlertTriangle,
    ShieldAlert,
    Flame,
    CheckCircle2,
} from "lucide-react";

const iconMap = {
    observations: Database,
    sources: Radio,
    anomalies: AlertTriangle,
    high: ShieldAlert,
    extreme: Flame,
    quality: CheckCircle2,
};

const StatCard = ({
    title,
    value,
    subtitle,
    type,
    trend,
}) => {

    const Icon = iconMap[type] || Database;

    return (
        <div className="stat-card">

            <div className="stat-card-top">

                <div className={`stat-icon ${type}`}>
                    <Icon size={20} />
                </div>

                {trend && (
                    <span className="stat-trend">
                        {trend}
                    </span>
                )}

            </div>

            <div className="stat-value">
                {value}
            </div>

            <div className="stat-title">
                {title}
            </div>

            <div className="stat-subtitle">
                {subtitle}
            </div>

        </div>
    );
};

export default StatCard;