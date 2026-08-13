import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const Login = () => {
    const navigate = useNavigate();
    const { login } = useAuth();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");

    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [showPassword, setShowPassword] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();

        setError("");
        setLoading(true);

        try {
            const data = await login(email, password);

            if (data.success) {
                navigate("/dashboard");
            } else {
                setError(data.message || "Login failed");
            }
        } catch (error) {
            if (error.response?.data?.message) {
                setError(error.response.data.message);
            } else {
                setError("Unable to connect to the server");
            }
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="auth-page">

            {/* LEFT SIDE */}
            <section className="auth-visual">

                <div className="visual-glow glow-one"></div>
                <div className="visual-glow glow-two"></div>

                <div className="brand">
                    <div className="brand-mark">
                        ◉
                    </div>

                    <div>
                        <h2>OCEAN</h2>
                        <span>INTELLIGENCE</span>
                    </div>
                </div>

                <div className="visual-content">

                    <p className="eyebrow">
                        HISTORICAL OCEAN DIGITAL TWIN
                    </p>

                    <h1>
                        Understand the
                        <span> ocean.</span>
                        <br />
                        Before it changes.
                    </h1>

                    <p className="visual-description">
                        A multi-source ocean intelligence platform
                        designed to detect anomalies, understand
                        ocean conditions and support better decisions.
                    </p>

                    <div className="feature-list">

                        <div className="feature-item">
                            <span>01</span>
                            <p>Observe</p>
                        </div>

                        <div className="feature-item">
                            <span>02</span>
                            <p>Detect</p>
                        </div>

                        <div className="feature-item">
                            <span>03</span>
                            <p>Predict</p>
                        </div>

                    </div>

                </div>

                {/* Decorative ocean waves */}
                <div className="ocean-waves">
                    <div className="wave wave-one"></div>
                    <div className="wave wave-two"></div>
                    <div className="wave wave-three"></div>
                </div>

                <div className="coordinates">
                    <span>LAT 12.9716° N</span>
                    <span>LON 80.2425° E</span>
                </div>

            </section>


            {/* RIGHT SIDE */}
            <section className="auth-form-section">

                <div className="auth-form-container">

                    <div className="mobile-brand">
                        <div className="brand-mark"></div>
                        <div>
                            <strong>OCEAN</strong>
                            <span>INTELLIGENCE</span>
                        </div>
                    </div>

                    <div className="form-heading">

                        <p className="form-eyebrow">
                            SECURE ACCESS
                        </p>

                        <h2>
                            Welcome back.
                        </h2>

                        <p>
                            Sign in to your ocean intelligence workspace.
                        </p>

                    </div>


                    <form onSubmit={handleSubmit}>

                        <div className="input-group">

                            <label>Email address</label>

                            <div className="input-wrapper">

                                <span className="input-icon">
                                    
                                </span>

                                <input
                                    type="email"
                                    placeholder="you@example.com"
                                    value={email}
                                    onChange={(e) =>
                                        setEmail(e.target.value)
                                    }
                                    required
                                />

                            </div>

                        </div>


                        <div className="input-group">

                            <label>Password</label>

                            <div className="input-wrapper">

                                <span className="input-icon">
                                    
                                </span>

                                <input
                                    type={
                                        showPassword
                                            ? "text"
                                            : "password"
                                    }
                                    placeholder="Enter your password"
                                    value={password}
                                    onChange={(e) =>
                                        setPassword(e.target.value)
                                    }
                                    required
                                />

                                <button
                                    type="button"
                                    className="password-toggle"
                                    onClick={() =>
                                        setShowPassword(!showPassword)
                                    }
                                >
                                    {showPassword ? "Hide" : "Show"}
                                </button>

                            </div>

                        </div>


                        {error && (
                            <div className="auth-error">
                                <span>!</span>
                                {error}
                            </div>
                        )}


                        <button
                            className="auth-submit"
                            type="submit"
                            disabled={loading}
                        >

                            {loading ? (
                                <>
                                    <span className="spinner"></span>
                                    Authenticating...
                                </>
                            ) : (
                                <>
                                    Sign in
                                    <span>→</span>
                                </>
                            )}

                        </button>

                    </form>


                    <div className="form-divider">
                        <span>OR</span>
                    </div>


                    <p className="switch-auth">
                        Don't have an account?

                        <Link to="/register">
                            Create account
                        </Link>
                    </p>
                </div>

            </section>

        </div>
    );
};

export default Login;