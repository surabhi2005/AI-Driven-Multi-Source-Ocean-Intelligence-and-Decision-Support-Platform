import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { registerUser } from "../services/authService";

const Register = () => {
    const navigate = useNavigate();

    const [formData, setFormData] = useState({
        full_name: "",
        email: "",
        password: "",
        role: "marine_user",
    });

    const [confirmPassword, setConfirmPassword] = useState("");

    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [loading, setLoading] = useState(false);

    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);

    const handleChange = (e) => {
        const { name, value } = e.target;

        setFormData((prev) => ({
            ...prev,
            [name]: value,
        }));

        setError("");
        setSuccess("");
    };

    const handleSubmit = async (e) => {
        e.preventDefault();

        setError("");
        setSuccess("");

        // Full name validation
        if (!formData.full_name.trim()) {
            setError("Please enter your full name.");
            return;
        }

        // Email validation
        if (!formData.email.trim()) {
            setError("Please enter your email address.");
            return;
        }

        // Password validation
        if (!formData.password) {
            setError("Please enter a password.");
            return;
        }

        if (formData.password.length < 6) {
            setError("Password must contain at least 6 characters.");
            return;
        }

        // Confirm password validation
        if (!confirmPassword) {
            setError("Please confirm your password.");
            return;
        }

        if (formData.password !== confirmPassword) {
            setError("Passwords do not match.");
            return;
        }

        // Role validation
        const allowedRoles = [
            "marine_user",
            "marine_authority",
            "admin",
            "researcher",
        ];

        if (!allowedRoles.includes(formData.role)) {
            setError("Please select a valid role.");
            return;
        }

        setLoading(true);

        try {
            const data = await registerUser(
                formData.full_name.trim(),
                formData.email.trim(),
                formData.password,
                formData.role
            );

            if (data.success) {
                setSuccess(
                    "Account created successfully. Redirecting to login..."
                );

                // Clear form
                setFormData({
                    full_name: "",
                    email: "",
                    password: "",
                    role: "marine_user",
                });

                setConfirmPassword("");

                // Redirect to login
                setTimeout(() => {
                    navigate("/login");
                }, 1500);
            } else {
                setError(data.message || "Registration failed.");
            }
        } catch (error) {
            console.error("Registration Error:", error);

            if (error.response?.data?.message) {
                setError(error.response.data.message);
            } else if (error.response?.data?.error) {
                setError(error.response.data.error);
            } else {
                setError("Unable to connect to the server.");
            }
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="auth-page">

            {/* =====================================================
                LEFT SIDE - OCEAN VISUAL
            ====================================================== */}

            <section className="auth-visual">

                <div className="visual-glow glow-one"></div>
                <div className="visual-glow glow-two"></div>

                {/* Brand */}
                <div className="brand">

                    <div className="brand-mark">
                        ◉
                    </div>

                    <div>
                        <h2>OCEAN</h2>
                        <span>INTELLIGENCE</span>
                    </div>

                </div>

                {/* Main Visual Content */}
                <div className="visual-content">

                    <p className="eyebrow">
                        JOIN THE INTELLIGENCE NETWORK
                    </p>

                    <h1>
                        See deeper.
                        <br />
                        <span>Know sooner.</span>
                    </h1>

                    <p className="visual-description">
                        Explore historical ocean conditions,
                        discover anomalies and work with
                        data-driven ocean intelligence.
                    </p>

                    {/* Features */}
                    <div className="feature-list">

                        <div className="feature-item">
                            <span>01</span>
                            <p>Multi-source data</p>
                        </div>

                        <div className="feature-item">
                            <span>02</span>
                            <p>Anomaly intelligence</p>
                        </div>

                        <div className="feature-item">
                            <span>03</span>
                            <p>Predictive insights</p>
                        </div>

                    </div>

                </div>

                {/* Ocean Waves */}
                <div className="ocean-waves">

                    <div className="wave wave-one"></div>
                    <div className="wave wave-two"></div>
                    <div className="wave wave-three"></div>

                </div>

                {/* Coordinates */}
                <div className="coordinates">

                    <span>OCEAN DATA SYSTEM</span>
                    <span>EST. 2026</span>

                </div>

            </section>


            {/* =====================================================
                RIGHT SIDE - REGISTER FORM
            ====================================================== */}

            <section className="auth-form-section">

                <div className="auth-form-container">

                    {/* Mobile Brand */}
                    <div className="mobile-brand">

                        <div className="brand-mark">
                            ◉
                        </div>

                        <div>
                            <strong>OCEAN</strong>
                            <span>INTELLIGENCE</span>
                        </div>

                    </div>


                    {/* Heading */}
                    <div className="form-heading">

                        <p className="form-eyebrow">
                            CREATE ACCOUNT
                        </p>

                        <h2>
                            Start exploring.
                        </h2>

                        <p>
                            Create your workspace in a few seconds.
                        </p>

                    </div>


                    {/* =================================================
                        REGISTER FORM
                    ================================================== */}

                    <form onSubmit={handleSubmit}>

                        {/* FULL NAME */}
                        <div className="input-group">

                            <label htmlFor="full_name">
                                Full name
                            </label>

                            <div className="input-wrapper">

                                <span className="input-icon">
                                    ◇
                                </span>

                                <input
                                    id="full_name"
                                    type="text"
                                    name="full_name"
                                    placeholder="Your full name"
                                    value={formData.full_name}
                                    onChange={handleChange}
                                    autoComplete="name"
                                    required
                                />

                            </div>

                        </div>


                        {/* EMAIL */}
                        <div className="input-group">

                            <label htmlFor="email">
                                Email address
                            </label>

                            <div className="input-wrapper">

                                <span className="input-icon">
                                    @
                                </span>

                                <input
                                    id="email"
                                    type="email"
                                    name="email"
                                    placeholder="you@example.com"
                                    value={formData.email}
                                    onChange={handleChange}
                                    autoComplete="email"
                                    required
                                />

                            </div>

                        </div>


                        {/* ROLE */}
                        <div className="input-group">

                            <label htmlFor="role">
                                Workspace role
                            </label>

                            <div className="input-wrapper">

                                <span className="input-icon">
                                    ◈
                                </span>

                                <select
                                    id="role"
                                    name="role"
                                    value={formData.role}
                                    onChange={handleChange}
                                    required
                                >

                                    <option value="marine_user">
                                        Marine User
                                    </option>

                                    <option value="marine_authority">
                                        Marine Authority
                                    </option>

                                    <option value="admin">
                                        Admin
                                    </option>

                                    <option value="researcher">
                                        Researcher
                                    </option>

                                </select>

                            </div>

                        </div>


                        {/* PASSWORD */}
                        <div className="input-group">

                            <label htmlFor="password">
                                Password
                            </label>

                            <div className="input-wrapper">

                                <span className="input-icon">
                                    
                                </span>

                                <input
                                    id="password"
                                    type={
                                        showPassword
                                            ? "text"
                                            : "password"
                                    }
                                    name="password"
                                    placeholder="Create a password"
                                    value={formData.password}
                                    onChange={handleChange}
                                    autoComplete="new-password"
                                    required
                                />

                                <button
                                    type="button"
                                    className="password-toggle"
                                    onClick={() =>
                                        setShowPassword(
                                            !showPassword
                                        )
                                    }
                                >
                                    {showPassword
                                        ? "Hide"
                                        : "Show"}
                                </button>

                            </div>

                        </div>


                        {/* CONFIRM PASSWORD */}
                        <div className="input-group">

                            <label htmlFor="confirmPassword">
                                Confirm password
                            </label>

                            <div className="input-wrapper">

                                <span className="input-icon">
                                    
                                </span>

                                <input
                                    id="confirmPassword"
                                    type={
                                        showConfirmPassword
                                            ? "text"
                                            : "password"
                                    }
                                    placeholder="Repeat your password"
                                    value={confirmPassword}
                                    onChange={(e) => {
                                        setConfirmPassword(
                                            e.target.value
                                        );
                                        setError("");
                                    }}
                                    autoComplete="new-password"
                                    required
                                />

                                <button
                                    type="button"
                                    className="password-toggle"
                                    onClick={() =>
                                        setShowConfirmPassword(
                                            !showConfirmPassword
                                        )
                                    }
                                >
                                    {showConfirmPassword
                                        ? "Hide"
                                        : "Show"}
                                </button>

                            </div>

                        </div>


                        {/* ERROR */}
                        {error && (
                            <div className="auth-error">

                                <span>!</span>

                                <span>
                                    {error}
                                </span>

                            </div>
                        )}


                        {/* SUCCESS */}
                        {success && (
                            <div className="auth-success">

                                <span>✓</span>

                                <span>
                                    {success}
                                </span>

                            </div>
                        )}


                        {/* SUBMIT */}
                        <button
                            className="auth-submit"
                            type="submit"
                            disabled={loading}
                        >

                            {loading ? (
                                <>
                                    <span className="spinner"></span>

                                    Creating account...
                                </>
                            ) : (
                                <>
                                    Create account

                                    <span>
                                        →
                                    </span>
                                </>
                            )}

                        </button>

                    </form>


                    {/* LOGIN LINK */}
                    <p className="switch-auth">

                        Already have an account?

                        <Link to="/login">
                            Sign in
                        </Link>

                    </p>


                    {/* SECURITY MESSAGE */}
                    <div className="security-note">

                        <span>◉</span>

                        <p>
                            Your credentials are securely
                            protected by encrypted authentication.
                        </p>

                    </div>

                </div>

            </section>

        </div>
    );
};

export default Register;