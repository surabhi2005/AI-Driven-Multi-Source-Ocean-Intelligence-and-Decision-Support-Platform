import React from "react";

import {
    BrowserRouter,
    Routes,
    Route,
    Navigate,
} from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";


// ============================================================
// PUBLIC PAGES
// ============================================================

import Login from "./pages/Login";
import Register from "./pages/Register";


// ============================================================
// LAYOUT
// ============================================================

import AppLayout from "./components/layout/AppLayout";


// ============================================================
// ROUTE GUARDS
// ============================================================

import RoleRoute from "./routes/RoleRoute";


// ============================================================
// DASHBOARDS
// ============================================================

import MarineUserDashboard
    from "./pages/dashboards/MarineUserDashboard";

import MarineAuthorityDashboard
    from "./pages/dashboards/MarineAuthorityDashboard";

import AlertCommand
    from "./pages/AlertCommand";

import ZoneManagement
    from "./pages/ZoneManagement";

import AdminDashboard
    from "./pages/dashboards/AdminDashboard";

import ResearcherDashboard
    from "./pages/dashboards/ResearcherDashboard";


// ============================================================
// MARINE USER PAGES
// ============================================================

import OceanMap
    from "./pages/OceanMap";

import OceanData
    from "./pages/OceanData";

import Anomalies
    from "./pages/Anomalies";

import Predictions
    from "./pages/Predictions";

import Analytics
    from "./pages/Analytics";

import RiskAnalysis
    from "./pages/RiskAnalysis";


// ============================================================
// SHARED PAGES
// ============================================================

import Profile
    from "./pages/Profile/Profile";


// ============================================================
// GLOBAL LAYOUT CSS
// ============================================================

import "./components/layout/layout.css";


// ============================================================
// ROLE-AWARE DEFAULT REDIRECT
// Reads role from localStorage and sends user to their home.
// ============================================================

const RoleDefaultRedirect = () => {
    let role = "marine_user";

    try {
        const stored = localStorage.getItem("user");
        if (stored) {
            role = JSON.parse(stored)?.role || "marine_user";
        }
    } catch {
        // ignore
    }

    const HOME = {
        marine_user:      "/dashboard",
        marine_authority: "/authority-dashboard",
        admin:            "/admin-dashboard",
        researcher:       "/researcher-dashboard",
    };

    return (
        <Navigate
            to={HOME[role] || "/login"}
            replace
        />
    );
};


// ============================================================
// APP
// ============================================================

function App() {

    return (

        <BrowserRouter>

            <AuthProvider>

                <Routes>


                    {/* ==================================================
                        PUBLIC ROUTES
                    ================================================== */}

                    <Route
                        path="/login"
                        element={
                            <Login />
                        }
                    />

                    <Route
                        path="/register"
                        element={
                            <Register />
                        }
                    />


                    {/* ==================================================
                        PROTECTED APPLICATION
                        AppLayout contains:
                        - Sidebar
                        - Topbar
                        - Main content
                    ================================================== */}

                    <Route
                        element={
                            <AppLayout />
                        }
                    >


                        {/* ==================================================
                            MARINE USER
                        ================================================== */}

                        <Route
                            element={
                                <RoleRoute
                                    allowedRoles={[
                                        "marine_user",
                                    ]}
                                />
                            }
                        >

                            <Route
                                path="/dashboard"
                                element={
                                    <MarineUserDashboard />
                                }
                            />

                            <Route
                                path="/ocean-map"
                                element={
                                    <OceanMap />
                                }
                            />

                            <Route
                                path="/ocean-data"
                                element={
                                    <OceanData />
                                }
                            />

                            <Route
                                path="/anomalies"
                                element={
                                    <Anomalies />
                                }
                            />

                            <Route
                                path="/predictions"
                                element={
                                    <Predictions />
                                }
                            />

                            <Route
                                path="/analytics"
                                element={
                                    <Analytics />
                                }
                            />

                            <Route
                                path="/risk-analysis"
                                element={
                                    <RiskAnalysis />
                                }
                            />

                        </Route>


                        {/* ==================================================
                            MARINE AUTHORITY
                        ================================================== */}

                        <Route
                            element={
                                <RoleRoute
                                    allowedRoles={[
                                        "marine_authority",
                                    ]}
                                />
                            }
                        >

                            <Route
                                path="/authority-dashboard"
                                element={
                                    <MarineAuthorityDashboard />
                                }
                            />

                            <Route
                                path="/authority-alerts"
                                element={
                                    <AlertCommand />
                                }
                            />

                            <Route
                                path="/authority-zones"
                                element={
                                    <ZoneManagement />
                                }
                            />

                        </Route>


                        {/* ==================================================
                            ADMIN
                        ================================================== */}

                        <Route
                            element={
                                <RoleRoute
                                    allowedRoles={[
                                        "admin",
                                    ]}
                                />
                            }
                        >

                            <Route
                                path="/admin-dashboard"
                                element={
                                    <AdminDashboard />
                                }
                            />

                        </Route>


                        {/* ==================================================
                            RESEARCHER
                        ================================================== */}

                        <Route
                            element={
                                <RoleRoute
                                    allowedRoles={[
                                        "researcher",
                                    ]}
                                />
                            }
                        >

                            <Route
                                path="/researcher-dashboard"
                                element={
                                    <ResearcherDashboard />
                                }
                            />

                        </Route>


                        {/* ==================================================
                            SHARED — accessible by all authenticated roles
                        ================================================== */}

                        <Route
                            element={
                                <RoleRoute
                                    allowedRoles={[
                                        "marine_user",
                                        "marine_authority",
                                        "admin",
                                        "researcher",
                                    ]}
                                />
                            }
                        >

                            <Route
                                path="/profile"
                                element={
                                    <Profile />
                                }
                            />

                        </Route>


                        {/* ==================================================
                            UNAUTHORIZED
                        ================================================== */}

                        <Route
                            path="/unauthorized"
                            element={
                                <div style={{
                                    display: "flex",
                                    flexDirection: "column",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    minHeight: "60vh",
                                    gap: "12px",
                                    color: "#526482",
                                    fontFamily: "inherit",
                                }}>
                                    <strong style={{ fontSize: 22, color: "#14264d" }}>
                                        Access Denied
                                    </strong>
                                    <p style={{ margin: 0, fontSize: 14 }}>
                                        You don't have permission to view this page.
                                    </p>
                                </div>
                            }
                        />


                    </Route>


                    {/* ==================================================
                        DEFAULT ROUTE — role-aware
                    ================================================== */}

                    <Route
                        path="/"
                        element={
                            <RoleDefaultRedirect />
                        }
                    />


                    {/* ==================================================
                        UNKNOWN ROUTE — role-aware fallback
                    ================================================== */}

                    <Route
                        path="*"
                        element={
                            <RoleDefaultRedirect />
                        }
                    />


                </Routes>

            </AuthProvider>

        </BrowserRouter>
    );
}


export default App;
