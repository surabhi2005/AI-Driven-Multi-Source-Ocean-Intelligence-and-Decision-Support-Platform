import React from "react";

const SectionHeader = ({
    title,
    subtitle,
    action,
}) => {

    return (
        <div className="section-header">

            <div>
                <h3>{title}</h3>

                {subtitle && (
                    <p>{subtitle}</p>
                )}
            </div>

            {action && (
                <button className="section-action">
                    {action}
                </button>
            )}

        </div>
    );
};

export default SectionHeader;