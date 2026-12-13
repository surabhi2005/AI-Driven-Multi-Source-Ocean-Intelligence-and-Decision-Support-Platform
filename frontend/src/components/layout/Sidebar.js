import React from "react";

import {
    NavLink,
    useNavigate
} from "react-router-dom";

import {
    LayoutDashboard,
    Map,
    Database,
    AlertTriangle,
    Activity,
    BarChart3,
    ShieldAlert,
    Settings,
    LogOut,
    Flame,
    Radio,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";


const Sidebar = () => {

    const navigate = useNavigate();

    const { logout } = useAuth();


    // =========================================================
    // LOAD USER
    // =========================================================

    let user = null;

    try {

        const storedUser =
            localStorage.getItem("user");

        user = storedUser
            ? JSON.parse(storedUser)
            : null;

    } catch (error) {

        console.error(
            "User parsing error:",
            error
        );

    }


    // =========================================================
    // USER INFORMATION
    // =========================================================

    const fullName =
        user?.full_name ||
        user?.name ||
        user?.username ||
        "User";


    const role =
        user?.role ||
        "marine_user";


    // =========================================================
    // ROLE NAME
    // =========================================================

    const getRoleName = () => {

        switch (role) {

            case "marine_user":
                return "Marine User";

            case "marine_authority":
                return "Marine Authority";

            case "admin":
                return "Admin";

            case "researcher":
                return "Researcher";

            default:
                return "User";

        }

    };


    // =========================================================
    // USER INITIAL
    // =========================================================

    const firstLetter =
        fullName
            .charAt(0)
            .toUpperCase();


    // =========================================================
    // LOGOUT
    // =========================================================

    const handleLogout = () => {

        logout();

        navigate(
            "/login",
            {
                replace: true
            }
        );

    };


    // =========================================================
    // PROFILE
    // =========================================================

    const handleProfile = () => {

        console.log(
            "Navigating to profile..."
        );

        navigate("/profile");

    };


    // =========================================================
    // RENDER
    // =========================================================

    return (

        <aside className="sidebar">


            {/* =================================================
                BRAND
            ================================================= */}

            <div className="sidebar-brand">

                <div className="brand-icon">
                    ◈
                </div>

                <div className="brand-text">

                    <h2>
                        OCEAN
                    </h2>

                    <span>
                        INTELLIGENCE
                    </span>

                </div>

            </div>


            {/* =================================================
                SYSTEM STATUS
            ================================================= */}

            <div className="system-status">

                <span className="system-status-dot"></span>

                <div className="system-status-content">

                    <strong>
                        System Online
                    </strong>

                    <span>
                        Ocean Intelligence
                    </span>

                </div>

            </div>


            {/* =================================================
                WORKSPACE
            ================================================= */}

            <div className="sidebar-section-title">
                WORKSPACE
            </div>


            <nav className="sidebar-nav">


                {/* =========================================
                    MARINE USER NAV
                ========================================= */}

                {role === "marine_user" && (
                    <>

                        <NavLink
                            to="/dashboard"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <LayoutDashboard size={18} />
                            <span>Overview</span>
                        </NavLink>

                        <NavLink
                            to="/ocean-map"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <Map size={18} />
                            <span>Ocean Map</span>
                        </NavLink>

                        <NavLink
                            to="/ocean-data"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <Database size={18} />
                            <span>Ocean Data</span>
                        </NavLink>

                        <NavLink
                            to="/anomalies"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <AlertTriangle size={18} />
                            <span>Anomalies</span>
                        </NavLink>

                        <NavLink
                            to="/predictions"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <Activity size={18} />
                            <span>Predictions</span>
                        </NavLink>

                        <NavLink
                            to="/analytics"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <BarChart3 size={18} />
                            <span>Analytics</span>
                        </NavLink>

                        <NavLink
                            to="/risk-analysis"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <ShieldAlert size={18} />
                            <span>Risk Analysis</span>
                        </NavLink>

                    </>
                )}


                {/* =========================================
                    MARINE AUTHORITY NAV
                ========================================= */}

                {role === "marine_authority" && (
                    <>

                        <NavLink
                            to="/authority-dashboard"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <LayoutDashboard size={18} />
                            <span>Situation Overview</span>
                        </NavLink>

                        <NavLink
                            to="/authority-alerts"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <Flame size={18} />
                            <span>Alert Command</span>
                        </NavLink>

                        <NavLink
                            to="/authority-zones"
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? "active" : ""}`
                            }
                        >
                            <Radio size={18} />
                            <span>Zone Management</span>
                        </NavLink>

                    </>
                )}


                {/* =========================================
                    OTHER ROLES — fallback to dashboard
                ========================================= */}

                {role !== "marine_user" && role !== "marine_authority" && (
                    <NavLink
                        to="/dashboard"
                        className={({ isActive }) =>
                            `sidebar-link ${isActive ? "active" : ""}`
                        }
                    >
                        <LayoutDashboard size={18} />
                        <span>Dashboard</span>
                    </NavLink>
                )}


            </nav>


            {/* =================================================
                ACCOUNT
            ================================================= */}

            <div className="sidebar-account">

                <div className="sidebar-section-title">
                    ACCOUNT
                </div>


                {/* PROFILE */}

                <button
                    className="profile-link"
                    type="button"
                    onClick={handleProfile}
                >

                    <Settings size={18} />

                    <span>
                        Profile
                    </span>

                </button>

            </div>


            {/* =================================================
                USER
            ================================================= */}

            <div className="sidebar-user">

                <div className="sidebar-user-avatar">

                    {firstLetter}

                </div>


                <div className="sidebar-user-info">

                    <strong>
                        {fullName}
                    </strong>

                    <span>
                        {getRoleName()}
                    </span>

                </div>

            </div>


            {/* =================================================
                LOGOUT
            ================================================= */}

            <div className="sidebar-bottom">

                <button
                    className="logout-button"
                    type="button"
                    onClick={handleLogout}
                >

                    <LogOut size={18} />

                    <span>
                        Logout
                    </span>

                </button>

            </div>


        </aside>

    );

};


export default Sidebar;