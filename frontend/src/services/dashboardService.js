import axios from "axios";

const API = axios.create({
    baseURL: "http://127.0.0.1:5000/api",
    headers: {
        "Content-Type": "application/json",
    },
});


// ============================================================
// JWT INTERCEPTOR
// ============================================================

API.interceptors.request.use(
    (config) => {

        const token =
            localStorage.getItem("access_token");

        if (token) {
            config.headers.Authorization =
                `Bearer ${token}`;
        }

        return config;
    },

    (error) => {
        return Promise.reject(error);
    }
);


// ============================================================
// MARINE USER DASHBOARD
// ============================================================

export const getMarineUserDashboard = async () => {

    const response = await API.get(
        "/dashboard/marine-user"
    );

    return response.data;
};


// ============================================================
// DASHBOARD SUMMARY
// ============================================================

export const getMarineUserSummary = async () => {

    const response = await API.get(
        "/dashboard/marine-user/summary"
    );

    return response.data;
};


// ============================================================
// OCEAN TRENDS
// ============================================================

export const getMarineUserTrends = async () => {

    const response = await API.get(
        "/dashboard/marine-user/trends"
    );

    return response.data;
};


// ============================================================
// ANOMALY DISTRIBUTION
// ============================================================

export const getAnomalyDistribution = async () => {

    const response = await API.get(
        "/dashboard/marine-user/anomaly-distribution"
    );

    return response.data;
};


export default API;