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


// ============================================================
// PROFILE
// ============================================================

import Profile
    from "./pages/Profile/Profile";


// ============================================================
// GLOBAL LAYOUT CSS
// ============================================================

import "./components/layout/layout.css";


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


                            {/* ------------------------------------------
                                DASHBOARD
                            ------------------------------------------ */}

                            <Route
                                path="/dashboard"
                                element={
                                    <MarineUserDashboard />
                                }
                            />


                            {/* ------------------------------------------
                                PROFILE
                            ------------------------------------------ */}

                            <Route
                                path="/profile"
                                element={
                                    <Profile />
                                }
                            />


                            {/* ------------------------------------------
                                OCEAN MAP
                            ------------------------------------------ */}

                            <Route
                                path="/ocean-map"
                                element={
                                    <OceanMap />
                                }
                            />


                            {/* ------------------------------------------
                                OCEAN DATA
                            ------------------------------------------ */}

                            <Route
                                path="/ocean-data"
                                element={
                                    <OceanData />
                                }
                            />


                            {/* ------------------------------------------
                                ANOMALIES
                            ------------------------------------------ */}

                            <Route
                                path="/anomalies"
                                element={
                                    <Anomalies />
                                }
                            />


                            {/* ------------------------------------------
                                PREDICTIONS
                            ------------------------------------------ */}

                            <Route
                                path="/predictions"
                                element={
                                    <Predictions />
                                }
                            />


                            {/* ------------------------------------------
                                ANALYTICS
                            ------------------------------------------ */}

                            <Route
                                path="/analytics"
                                element={
                                    <Analytics />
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


                    </Route>


                    {/* ==================================================
                        DEFAULT ROUTE
                    ================================================== */}

                    <Route
                        path="/"
                        element={
                            <Navigate
                                to="/dashboard"
                                replace
                            />
                        }
                    />


                    {/* ==================================================
                        UNKNOWN ROUTE
                    ================================================== */}

                    <Route
                        path="*"
                        element={
                            <Navigate
                                to="/dashboard"
                                replace
                            />
                        }
                    />


                </Routes>

            </AuthProvider>

        </BrowserRouter>
    );
}


export default App;