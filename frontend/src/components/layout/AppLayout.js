import React from "react";
import { Outlet } from "react-router-dom";

import Sidebar from "./Sidebar";
import Topbar from "./Topbar";

import "./layout.css";

const AppLayout = () => {
    return (
        <div className="app-layout">

            {/* LEFT SIDEBAR */}
            <Sidebar />

            {/* RIGHT APPLICATION AREA */}
            <div className="app-main">

                {/* TOP HEADER */}
                <Topbar />

                {/* PAGE CONTENT */}
                <main className="app-content">
                    <Outlet />
                </main>

            </div>

        </div>
    );
};

export default AppLayout;