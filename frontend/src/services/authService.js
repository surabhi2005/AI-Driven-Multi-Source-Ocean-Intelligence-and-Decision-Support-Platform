import api from "./api";

export const loginUser = async (email, password) => {
    const response = await api.post("/api/auth/login", {
        email,
        password,
    });

    return response.data;
};

export const registerUser = async (
    full_name,
    email,
    password,
    role
) => {
    const response = await api.post("/api/auth/register", {
        full_name,
        email,
        password,
        role,
    });

    return response.data;
};

export const getCurrentUser = async () => {
    const response = await api.get("/api/auth/profile");

    return response.data;
};

export const logoutUser = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
};