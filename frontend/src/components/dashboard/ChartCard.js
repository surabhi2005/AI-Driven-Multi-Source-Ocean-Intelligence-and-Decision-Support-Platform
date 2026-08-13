import React from "react";

const ChartCard = ({
    title,
    label,
    subtitle,
    badge,
    children,
    className = "",
}) => {

    return (
        <div className={`chart-card ${className}`}>

            {/* Header */}
            <div className="chart-header">

                <div>

                    {label && (
                        <span className="chart-label">
                            {label}
                        </span>
                    )}

                    {title && (
                        <h3>
                            {title}
                        </h3>
                    )}

                    {subtitle && (
                        <p>
                            {subtitle}
                        </p>
                    )}

                </div>


                {badge && (
                    <div className="chart-badge">
                        {badge}
                    </div>
                )}

            </div>


            {/* Chart Content */}
            <div className="chart-content">
                {children}
            </div>

        </div>
    );
};

export default ChartCard;