import React, { useEffect, useState } from "react";

import {
    User,
    Mail,
    Shield,
    Calendar,
    RefreshCw,
    LogOut,
    Edit3,
    CheckCircle,
    AlertCircle,
    Save,
    X,
    Lock,
    Eye,
    EyeOff,
    KeyRound,
} from "lucide-react";

import "./profile.css";


const API_BASE =
    process.env.REACT_APP_API_URL ||
    "http://localhost:5000";


const Profile = () => {

    // =========================================================
    // PROFILE STATE
    // =========================================================

    const [user, setUser] = useState(null);

    const [loading, setLoading] = useState(true);

    const [refreshing, setRefreshing] = useState(false);

    const [saving, setSaving] = useState(false);

    const [changingPassword, setChangingPassword] =
        useState(false);


    // =========================================================
    // EDIT PROFILE
    // =========================================================

    const [editing, setEditing] = useState(false);

    const [editForm, setEditForm] = useState({
        full_name: "",
        email: "",
    });


    // =========================================================
    // PASSWORD
    // =========================================================

    const [showPasswordForm, setShowPasswordForm] =
        useState(false);

    const [showCurrentPassword, setShowCurrentPassword] =
        useState(false);

    const [showNewPassword, setShowNewPassword] =
        useState(false);

    const [showConfirmPassword, setShowConfirmPassword] =
        useState(false);

    const [passwordForm, setPasswordForm] = useState({
        current_password: "",
        new_password: "",
        confirm_password: "",
    });


    // =========================================================
    // MESSAGES
    // =========================================================

    const [error, setError] = useState("");

    const [success, setSuccess] = useState("");


    // =========================================================
    // GET JWT TOKEN
    // =========================================================

    const getToken = () => {

        return (
            localStorage.getItem("access_token") ||
            localStorage.getItem("token")
        );

    };


    // =========================================================
    // LOAD PROFILE
    // =========================================================

    const fetchProfile = async () => {

        try {

            setError("");

            const token = getToken();

            if (!token) {

                throw new Error(
                    "Authentication token not found. Please login again."
                );

            }


            const response = await fetch(
                `${API_BASE}/api/auth/profile`,
                {
                    method: "GET",

                    headers: {
                        "Content-Type": "application/json",

                        Authorization:
                            `Bearer ${token}`,
                    },
                }
            );


            const result =
                await response.json();


            if (!response.ok) {

                throw new Error(
                    result.message ||
                    `Unable to load profile (${response.status})`
                );

            }


            if (!result.success) {

                throw new Error(
                    result.message ||
                    "Unable to load profile"
                );

            }


            const profileUser =
                result.user ||
                result.data ||
                null;


            setUser(profileUser);


            // Keep localStorage synchronized

            if (profileUser) {

                localStorage.setItem(
                    "user",
                    JSON.stringify(profileUser)
                );

            }


        } catch (err) {

            console.error(
                "Profile error:",
                err
            );


            setError(
                err.message ||
                "Failed to load profile"
            );


            // Fallback to localStorage

            try {

                const storedUser =
                    localStorage.getItem("user");


                if (storedUser) {

                    setUser(
                        JSON.parse(storedUser)
                    );

                }

            } catch (storageError) {

                console.error(
                    "Local storage error:",
                    storageError
                );

            }

        }

    };


    // =========================================================
    // INITIAL LOAD
    // =========================================================

    useEffect(() => {

        const load = async () => {

            setLoading(true);

            await fetchProfile();

            setLoading(false);

        };


        load();

    }, []);


    // =========================================================
    // REFRESH
    // =========================================================

    const handleRefresh = async () => {

        setRefreshing(true);

        setSuccess("");

        await fetchProfile();

        setRefreshing(false);

    };


    // =========================================================
    // EDIT PROFILE
    // =========================================================

    const handleEditProfile = () => {

        setError("");

        setSuccess("");


        setEditForm({

            full_name:
                user?.full_name ||
                user?.name ||
                "",

            email:
                user?.email ||
                "",
        });


        setEditing(true);

    };


    // =========================================================
    // EDIT INPUT
    // =========================================================

    const handleEditChange = (e) => {

        const {
            name,
            value
        } = e.target;


        setEditForm((previous) => ({

            ...previous,

            [name]: value,

        }));

    };


    // =========================================================
    // CANCEL EDIT
    // =========================================================

    const handleCancelEdit = () => {

        setEditing(false);

        setEditForm({

            full_name:
                user?.full_name ||
                user?.name ||
                "",

            email:
                user?.email ||
                "",
        });

        setError("");

    };


    // =========================================================
    // SAVE PROFILE
    // =========================================================

    const handleSaveProfile = async () => {

        try {

            setSaving(true);

            setError("");

            setSuccess("");


            const token = getToken();


            if (!token) {

                throw new Error(
                    "Authentication token not found"
                );

            }


            const fullName =
                editForm.full_name.trim();


            const email =
                editForm.email.trim().toLowerCase();


            if (!fullName) {

                throw new Error(
                    "Full name is required"
                );

            }


            if (!email) {

                throw new Error(
                    "Email address is required"
                );

            }


            if (!email.includes("@")) {

                throw new Error(
                    "Please enter a valid email address"
                );

            }


            const response = await fetch(
                `${API_BASE}/api/auth/profile`,
                {
                    method: "PUT",

                    headers: {
                        "Content-Type":
                            "application/json",

                        Authorization:
                            `Bearer ${token}`,
                    },

                    body: JSON.stringify({

                        full_name:
                            fullName,

                        email:
                            email,

                    }),
                }
            );


            const result =
                await response.json();


            if (!response.ok) {

                throw new Error(
                    result.message ||
                    `Failed to update profile (${response.status})`
                );

            }


            if (!result.success) {

                throw new Error(
                    result.message ||
                    "Failed to update profile"
                );

            }


            const updatedUser =
                result.user;


            setUser(updatedUser);


            localStorage.setItem(
                "user",
                JSON.stringify(updatedUser)
            );


            setEditForm({

                full_name:
                    updatedUser.full_name,

                email:
                    updatedUser.email,

            });


            setEditing(false);


            setSuccess(
                "Profile updated successfully."
            );


        } catch (err) {

            console.error(
                "Update profile error:",
                err
            );


            setError(
                err.message ||
                "Failed to update profile"
            );

        } finally {

            setSaving(false);

        }

    };


    // =========================================================
    // PASSWORD INPUT
    // =========================================================

    const handlePasswordChange = (e) => {

        const {
            name,
            value
        } = e.target;


        setPasswordForm((previous) => ({

            ...previous,

            [name]: value,

        }));

    };


    // =========================================================
    // OPEN PASSWORD FORM
    // =========================================================

    const handleOpenPasswordForm = () => {

        setError("");

        setSuccess("");


        setPasswordForm({

            current_password: "",

            new_password: "",

            confirm_password: "",

        });


        setShowCurrentPassword(false);

        setShowNewPassword(false);

        setShowConfirmPassword(false);


        setShowPasswordForm(true);

    };


    // =========================================================
    // CANCEL PASSWORD
    // =========================================================

    const handleCancelPassword = () => {

        setShowPasswordForm(false);


        setPasswordForm({

            current_password: "",

            new_password: "",

            confirm_password: "",

        });


        setShowCurrentPassword(false);

        setShowNewPassword(false);

        setShowConfirmPassword(false);

    };


    // =========================================================
    // CHANGE PASSWORD
    // =========================================================

    const handleChangePassword = async () => {

        try {

            setChangingPassword(true);

            setError("");

            setSuccess("");


            const token = getToken();


            if (!token) {

                throw new Error(
                    "Authentication token not found. Please login again."
                );

            }


            const currentPassword =
                passwordForm.current_password.trim();


            const newPassword =
                passwordForm.new_password;


            const confirmPassword =
                passwordForm.confirm_password;


            // =================================================
            // FRONTEND VALIDATION
            // =================================================

            if (!currentPassword) {

                throw new Error(
                    "Current password is required"
                );

            }


            if (!newPassword) {

                throw new Error(
                    "New password is required"
                );

            }


            if (newPassword.length < 8) {

                throw new Error(
                    "New password must contain at least 8 characters"
                );

            }


            if (!confirmPassword) {

                throw new Error(
                    "Please confirm your new password"
                );

            }


            if (
                newPassword !==
                confirmPassword
            ) {

                throw new Error(
                    "New password and confirm password do not match"
                );

            }


            if (
                currentPassword ===
                newPassword
            ) {

                throw new Error(
                    "New password must be different from the current password"
                );

            }


            // =================================================
            // API REQUEST
            // =================================================

            const response = await fetch(
                `${API_BASE}/api/auth/change-password`,
                {
                    method: "POST",

                    headers: {

                        "Content-Type":
                            "application/json",

                        Authorization:
                            `Bearer ${token}`,

                    },

                    // IMPORTANT:
                    // Send ALL THREE password fields

                    body: JSON.stringify({

                        current_password:
                            currentPassword,

                        new_password:
                            newPassword,

                        confirm_password:
                            confirmPassword,

                    }),
                }
            );


            const result =
                await response.json();


            console.log(
                "Password API status:",
                response.status
            );

            console.log(
                "Password API response:",
                result
            );


            if (!response.ok) {

                throw new Error(
                    result.message ||
                    `Failed to change password (${response.status})`
                );

            }


            if (!result.success) {

                throw new Error(
                    result.message ||
                    "Failed to change password"
                );

            }


            // =================================================
            // SUCCESS
            // =================================================

            setPasswordForm({

                current_password: "",

                new_password: "",

                confirm_password: "",

            });


            setShowPasswordForm(false);


            setSuccess(
                "Password changed successfully."
            );


        } catch (err) {

            console.error(
                "Change password error:",
                err
            );


            setError(
                err.message ||
                "Failed to change password"
            );

        } finally {

            setChangingPassword(false);

        }

    };


    // =========================================================
    // LOGOUT
    // =========================================================

    const handleLogout = () => {

        localStorage.removeItem(
            "access_token"
        );

        localStorage.removeItem(
            "token"
        );

        localStorage.removeItem(
            "user"
        );


        window.location.href =
            "/login";

    };


    // =========================================================
    // HELPERS
    // =========================================================

    const getName = () => {

        return (
            user?.full_name ||
            user?.name ||
            "Ocean User"
        );

    };


    const getEmail = () => {

        return (
            user?.email ||
            "Not available"
        );

    };


    const getRole = () => {

        return (
            user?.role ||
            user?.user_role ||
            "Marine User"
        );

    };


    const getUserId = () => {

        return (
            user?.id ||
            user?.user_id ||
            "—"
        );

    };


    const getInitials = () => {

        const name =
            getName();


        return name

            .split(/\s+/)

            .filter(Boolean)

            .map(
                (part) =>
                    part.charAt(0)
            )

            .join("")

            .substring(0, 2)

            .toUpperCase();

    };


    const getCreatedDate = () => {

        const date =
            user?.created_at ||
            user?.createdAt;


        if (!date) {

            return "Not available";

        }


        const parsedDate =
            new Date(date);


        if (
            Number.isNaN(
                parsedDate.getTime()
            )
        ) {

            return "Not available";

        }


        return parsedDate.toLocaleDateString(
            "en-IN",
            {
                day: "2-digit",

                month: "short",

                year: "numeric",
            }
        );

    };


    // =========================================================
    // LOADING
    // =========================================================

    if (loading) {

        return (

            <div className="profile-page">

                <div className="profile-loading">

                    <RefreshCw
                        size={24}
                        className="profile-spinner"
                    />

                    <span>
                        Loading profile...
                    </span>

                </div>

            </div>

        );

    }


    // =========================================================
    // PAGE
    // =========================================================

    return (

        <div className="profile-page">

            {/* =================================================
                HEADER
            ================================================= */}

            <div className="profile-page-header">

                <div>

                    <div className="profile-eyebrow">
                        OCEAN INTELLIGENCE
                    </div>

                    <h1>
                        Profile
                    </h1>

                    <p>
                        Manage your account information
                        and marine intelligence access.
                    </p>

                </div>


                <button
                    className="profile-refresh-btn"
                    onClick={handleRefresh}
                    disabled={refreshing}
                    type="button"
                >

                    <RefreshCw
                        size={16}
                        className={
                            refreshing
                                ? "profile-spinner"
                                : ""
                        }
                    />

                    {refreshing
                        ? "Refreshing..."
                        : "Refresh"}

                </button>

            </div>


            {/* =================================================
                ERROR
            ================================================= */}

            {error && (

                <div className="profile-message profile-error">

                    <AlertCircle size={20} />

                    <div>

                        <strong>
                            Something went wrong
                        </strong>

                        <span>
                            {error}
                        </span>

                    </div>

                    <button
                        type="button"
                        onClick={() => setError("")}
                    >
                        <X size={15} />
                    </button>

                </div>

            )}


            {/* =================================================
                SUCCESS
            ================================================= */}

            {success && (

                <div className="profile-message profile-success">

                    <CheckCircle size={20} />

                    <div>

                        <strong>
                            Success
                        </strong>

                        <span>
                            {success}
                        </span>

                    </div>

                    <button
                        type="button"
                        onClick={() => setSuccess("")}
                    >
                        <X size={15} />
                    </button>

                </div>

            )}


            {/* =================================================
                PROFILE HERO
            ================================================= */}

            <section className="profile-card profile-hero">

                <div className="profile-avatar">

                    {getInitials()}

                </div>


                <div className="profile-hero-info">

                    <h2>
                        {getName()}
                    </h2>

                    <p>
                        {getEmail()}
                    </p>

                    <div className="profile-role">

                        <Shield size={14} />

                        {getRole()}

                    </div>

                </div>


                <div className="profile-active">

                    <span className="profile-active-dot"></span>

                    Active account

                </div>

            </section>


            {/* =================================================
                PERSONAL INFORMATION
            ================================================= */}

            <section className="profile-card">

                <div className="profile-section-header">

                    <div>

                        <h2>
                            Personal Information
                        </h2>

                        <p>
                            Information associated with
                            your Ocean Intelligence account.
                        </p>

                    </div>


                    {!editing && (

                        <button
                            className="profile-edit-btn"
                            type="button"
                            onClick={handleEditProfile}
                        >

                            <Edit3 size={15} />

                            Edit Profile

                        </button>

                    )}

                </div>


                {/* =================================================
                    EDIT MODE
                ================================================= */}

                {editing ? (

                    <div className="profile-edit-form">

                        <div className="profile-form-group">

                            <label>
                                Full Name
                            </label>

                            <div className="profile-input-wrapper">

                                <User size={17} />

                                <input
                                    type="text"
                                    name="full_name"
                                    value={
                                        editForm.full_name
                                    }
                                    onChange={
                                        handleEditChange
                                    }
                                    placeholder="Enter full name"
                                />

                            </div>

                        </div>


                        <div className="profile-form-group">

                            <label>
                                Email Address
                            </label>

                            <div className="profile-input-wrapper">

                                <Mail size={17} />

                                <input
                                    type="email"
                                    name="email"
                                    value={
                                        editForm.email
                                    }
                                    onChange={
                                        handleEditChange
                                    }
                                    placeholder="Enter email address"
                                />

                            </div>

                        </div>


                        <div className="profile-form-readonly">

                            <label>
                                Account Role
                            </label>

                            <div>

                                <Shield size={17} />

                                <span>
                                    {getRole()}
                                </span>

                            </div>

                        </div>


                        <div className="profile-form-readonly">

                            <label>
                                User ID
                            </label>

                            <div>

                                <CheckCircle size={17} />

                                <span>
                                    #{getUserId()}
                                </span>

                            </div>

                        </div>


                        <div className="profile-form-actions">

                            <button
                                type="button"
                                className="profile-cancel-btn"
                                onClick={
                                    handleCancelEdit
                                }
                                disabled={saving}
                            >

                                <X size={16} />

                                Cancel

                            </button>


                            <button
                                type="button"
                                className="profile-save-btn"
                                onClick={
                                    handleSaveProfile
                                }
                                disabled={saving}
                            >

                                <Save size={16} />

                                {saving
                                    ? "Saving..."
                                    : "Save Changes"}

                            </button>

                        </div>

                    </div>

                ) : (

                    /* =================================================
                       DISPLAY MODE
                    ================================================= */

                    <div className="profile-info-grid">

                        <div className="profile-info-item">

                            <div className="profile-info-icon">

                                <User size={18} />

                            </div>

                            <div>

                                <span>
                                    Full Name
                                </span>

                                <strong>
                                    {getName()}
                                </strong>

                            </div>

                        </div>


                        <div className="profile-info-item">

                            <div className="profile-info-icon">

                                <Mail size={18} />

                            </div>

                            <div>

                                <span>
                                    Email Address
                                </span>

                                <strong>
                                    {getEmail()}
                                </strong>

                            </div>

                        </div>


                        <div className="profile-info-item">

                            <div className="profile-info-icon">

                                <Shield size={18} />

                            </div>

                            <div>

                                <span>
                                    Account Role
                                </span>

                                <strong>
                                    {getRole()}
                                </strong>

                            </div>

                        </div>


                        <div className="profile-info-item">

                            <div className="profile-info-icon">

                                <Calendar size={18} />

                            </div>

                            <div>

                                <span>
                                    Member Since
                                </span>

                                <strong>
                                    {getCreatedDate()}
                                </strong>

                            </div>

                        </div>


                        <div className="profile-info-item">

                            <div className="profile-info-icon">

                                <CheckCircle size={18} />

                            </div>

                            <div>

                                <span>
                                    User ID
                                </span>

                                <strong>
                                    #{getUserId()}
                                </strong>

                            </div>

                        </div>

                    </div>

                )}

            </section>


            {/* =================================================
                ACCOUNT SECURITY
            ================================================= */}

            <section className="profile-card profile-security-section">

                <div className="profile-security-header">

                    <div className="profile-security-icon">

                        <Shield size={22} />

                    </div>


                    <div className="profile-security-content">

                        <h3>
                            Account Security
                        </h3>

                        <p>
                            Manage your password and
                            protect your Ocean Intelligence
                            account.
                        </p>

                    </div>


                    {!showPasswordForm && (

                        <div className="profile-security-status">

                            <span></span>

                            Authenticated

                        </div>

                    )}

                </div>


                {!showPasswordForm && (

                    <button
                        type="button"
                        className="profile-password-btn"
                        onClick={
                            handleOpenPasswordForm
                        }
                    >

                        <KeyRound size={16} />

                        Change Password

                    </button>

                )}


                {/* =================================================
                    PASSWORD FORM
                ================================================= */}

                {showPasswordForm && (

                    <div className="password-form">

                        {/* CURRENT PASSWORD */}

                        <div className="password-form-group">

                            <label>
                                Current Password
                            </label>

                            <div className="password-input-wrapper">

                                <Lock size={17} />

                                <input
                                    type={
                                        showCurrentPassword
                                            ? "text"
                                            : "password"
                                    }
                                    name="current_password"
                                    value={
                                        passwordForm.current_password
                                    }
                                    onChange={
                                        handlePasswordChange
                                    }
                                    placeholder="Enter current password"
                                    autoComplete="current-password"
                                />

                                <button
                                    type="button"
                                    onClick={() =>
                                        setShowCurrentPassword(
                                            (value) =>
                                                !value
                                        )
                                    }
                                    aria-label={
                                        showCurrentPassword
                                            ? "Hide password"
                                            : "Show password"
                                    }
                                >

                                    {showCurrentPassword
                                        ? <EyeOff size={17} />
                                        : <Eye size={17} />
                                    }

                                </button>

                            </div>

                        </div>


                        {/* NEW PASSWORD */}

                        <div className="password-form-group">

                            <label>
                                New Password
                            </label>

                            <div className="password-input-wrapper">

                                <Lock size={17} />

                                <input
                                    type={
                                        showNewPassword
                                            ? "text"
                                            : "password"
                                    }
                                    name="new_password"
                                    value={
                                        passwordForm.new_password
                                    }
                                    onChange={
                                        handlePasswordChange
                                    }
                                    placeholder="Minimum 8 characters"
                                    autoComplete="new-password"
                                />

                                <button
                                    type="button"
                                    onClick={() =>
                                        setShowNewPassword(
                                            (value) =>
                                                !value
                                        )
                                    }
                                    aria-label={
                                        showNewPassword
                                            ? "Hide password"
                                            : "Show password"
                                    }
                                >

                                    {showNewPassword
                                        ? <EyeOff size={17} />
                                        : <Eye size={17} />
                                    }

                                </button>

                            </div>

                        </div>


                        {/* CONFIRM PASSWORD */}

                        <div className="password-form-group">

                            <label>
                                Confirm New Password
                            </label>

                            <div className="password-input-wrapper">

                                <Lock size={17} />

                                <input
                                    type={
                                        showConfirmPassword
                                            ? "text"
                                            : "password"
                                    }
                                    name="confirm_password"
                                    value={
                                        passwordForm.confirm_password
                                    }
                                    onChange={
                                        handlePasswordChange
                                    }
                                    placeholder="Re-enter new password"
                                    autoComplete="new-password"
                                />

                                <button
                                    type="button"
                                    onClick={() =>
                                        setShowConfirmPassword(
                                            (value) =>
                                                !value
                                        )
                                    }
                                    aria-label={
                                        showConfirmPassword
                                            ? "Hide password"
                                            : "Show password"
                                    }
                                >

                                    {showConfirmPassword
                                        ? <EyeOff size={17} />
                                        : <Eye size={17} />
                                    }

                                </button>

                            </div>

                        </div>


                        {/* PASSWORD ACTIONS */}

                        <div className="password-form-actions">

                            <button
                                type="button"
                                className="profile-cancel-btn"
                                onClick={
                                    handleCancelPassword
                                }
                                disabled={
                                    changingPassword
                                }
                            >

                                <X size={16} />

                                Cancel

                            </button>


                            <button
                                type="button"
                                className="profile-save-btn"
                                onClick={
                                    handleChangePassword
                                }
                                disabled={
                                    changingPassword
                                }
                            >

                                <Lock size={16} />

                                {changingPassword
                                    ? "Updating..."
                                    : "Update Password"}

                            </button>

                        </div>

                    </div>

                )}

            </section>


            {/* =================================================
                LOGOUT
            ================================================= */}

            <section className="profile-card profile-logout-card">

                <div>

                    <h3>
                        Sign out
                    </h3>

                    <p>
                        Sign out of your Ocean Intelligence
                        account on this device.
                    </p>

                </div>


                <button
                    className="profile-logout-btn"
                    onClick={handleLogout}
                    type="button"
                >

                    <LogOut size={17} />

                    Logout

                </button>

            </section>

        </div>

    );

};


export default Profile;