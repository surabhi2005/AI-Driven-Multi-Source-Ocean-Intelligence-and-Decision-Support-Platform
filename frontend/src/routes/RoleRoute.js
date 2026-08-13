import React from "react";
import {
    Navigate,
    Outlet,
} from "react-router-dom";

const RoleRoute = ({ allowedRoles }) => {

    const token = localStorage.getItem("access_token");
    const storedUser = localStorage.getItem("user");

    if (!token) {
        return (
            <Navigate
                to="/login"
                replace
            />
        );
    }

    if (!storedUser) {
        return (
            <Navigate
                to="/login"
                replace
            />
        );
    }

    let user;

    try {

        user = JSON.parse(storedUser);

    } catch (error) {

        localStorage.removeItem("access_token");
        localStorage.removeItem("user");

        return (
            <Navigate
                to="/login"
                replace
            />
        );
    }

    if (!allowedRoles.includes(user.role)) {

        return (
            <Navigate
                to="/unauthorized"
                replace
            />
        );
    }

    return <Outlet />;
};

export default RoleRoute;