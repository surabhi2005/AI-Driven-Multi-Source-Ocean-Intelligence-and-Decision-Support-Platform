import React, { useEffect, useRef, useState } from "react";

import {
    Search,
    ChevronDown,
    LayoutDashboard,
    Map,
    Database,
    AlertTriangle,
    Activity,
    BarChart3,
    UserRound
} from "lucide-react";

import { useNavigate } from "react-router-dom";

import { useAuth } from "../../context/AuthContext";


const Topbar = () => {

    const navigate = useNavigate();

    const { user: authUser } = useAuth();


    // =========================================================
    // USER
    // =========================================================

    let storedUser = null;

    try {

        const userData =
            localStorage.getItem("user");

        storedUser =
            userData
                ? JSON.parse(userData)
                : null;

    } catch (error) {

        console.error(
            "User parsing error:",
            error
        );

    }


    const user =
        authUser ||
        storedUser ||
        {};


    const fullName =
        user?.full_name ||
        "User";


    const role =
        user?.role ||
        "marine_user";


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


    const firstLetter =
        fullName
            .charAt(0)
            .toUpperCase();


    // =========================================================
    // SEARCH
    // =========================================================

    const [search, setSearch] =
        useState("");

    const [showResults, setShowResults] =
        useState(false);


    const searchRef =
        useRef(null);


    // =========================================================
    // SEARCHABLE PAGES
    // =========================================================

    const pages = [

        {
            name: "Overview",
            description:
                "Ocean intelligence dashboard",
            path: "/dashboard",
            keywords: [
                "overview",
                "dashboard",
                "home"
            ],
            icon: LayoutDashboard
        },

        {
            name: "Ocean Map",
            description:
                "Explore live ocean observations",
            path: "/ocean-map",
            keywords: [
                "ocean map",
                "map",
                "ocean",
                "location",
                "observations"
            ],
            icon: Map
        },

        {
            name: "Ocean Data",
            description:
                "Browse ocean observation data",
            path: "/ocean-data",
            keywords: [
                "ocean data",
                "data",
                "observations"
            ],
            icon: Database
        },

        {
            name: "Anomalies",
            description:
                "View validated ocean anomalies",
            path: "/anomalies",
            keywords: [
                "anomalies",
                "anomaly",
                "severity",
                "extreme",
                "high"
            ],
            icon: AlertTriangle
        },

        {
            name: "Predictions",
            description:
                "View ocean predictions",
            path: "/predictions",
            keywords: [
                "predictions",
                "prediction",
                "forecast"
            ],
            icon: Activity
        },

        {
            name: "Analytics",
            description:
                "Ocean analytics and patterns",
            path: "/analytics",
            keywords: [
                "analytics",
                "analysis",
                "charts"
            ],
            icon: BarChart3
        },

        {
            name: "Profile",
            description:
                "View your account profile",
            path: "/profile",
            keywords: [
                "profile",
                "account",
                "user"
            ],
            icon: UserRound
        }

    ];


    // =========================================================
    // FILTER RESULTS
    // =========================================================

    const filteredPages =
        search.trim() === ""
            ? []
            : pages.filter((page) => {

                const query =
                    search
                        .trim()
                        .toLowerCase();


                return (

                    page.name
                        .toLowerCase()
                        .includes(query)

                    ||

                    page.description
                        .toLowerCase()
                        .includes(query)

                    ||

                    page.keywords.some(
                        (keyword) =>
                            keyword
                                .toLowerCase()
                                .includes(query)
                    )

                );

            });


    // =========================================================
    // NAVIGATE TO SEARCH RESULT
    // =========================================================

    const goToPage = (path) => {

        navigate(path);

        setSearch("");

        setShowResults(false);

    };


    // =========================================================
    // SUBMIT SEARCH
    // =========================================================

    const handleSearch = (event) => {

        event.preventDefault();


        const query =
            search
                .trim()
                .toLowerCase();


        if (!query) {
            return;
        }


        // Exact match first

        const exactMatch =
            pages.find((page) => {

                return (

                    page.name
                        .toLowerCase() === query

                    ||

                    page.keywords.some(
                        (keyword) =>
                            keyword
                                .toLowerCase() === query
                    )

                );

            });


        if (exactMatch) {

            goToPage(
                exactMatch.path
            );

            return;

        }


        // Partial match

        if (filteredPages.length > 0) {

            goToPage(
                filteredPages[0].path
            );

        }

    };


    // =========================================================
    // CTRL + K
    // =========================================================

    useEffect(() => {

        const handleKeyboardShortcut =
            (event) => {

                if (
                    event.ctrlKey &&
                    event.key.toLowerCase() === "k"
                ) {

                    event.preventDefault();


                    searchRef.current?.focus();


                    setShowResults(true);

                }

            };


        document.addEventListener(
            "keydown",
            handleKeyboardShortcut
        );


        return () => {

            document.removeEventListener(
                "keydown",
                handleKeyboardShortcut
            );

        };

    }, []);


    // =========================================================
    // CLOSE RESULTS WHEN CLICKING OUTSIDE
    // =========================================================

    useEffect(() => {

        const handleOutsideClick =
            (event) => {

                if (
                    searchRef.current &&
                    !searchRef.current.contains(
                        event.target
                    )
                ) {

                    setShowResults(false);

                }

            };


        document.addEventListener(
            "mousedown",
            handleOutsideClick
        );


        return () => {

            document.removeEventListener(
                "mousedown",
                handleOutsideClick
            );

        };

    }, []);


    // =========================================================
    // RENDER
    // =========================================================

    return (

        <header className="topbar">


            {/* =================================================
                SEARCH
            ================================================= */}

            <div
                className="topbar-search-wrapper"
                ref={searchRef}
            >

                <form
                    className="topbar-search"
                    onSubmit={handleSearch}
                >

                    <Search
                        size={18}
                        className="topbar-search-icon"
                    />


                    <input
                        type="text"

                        value={search}

                        onChange={(event) => {

                            setSearch(
                                event.target.value
                            );

                            setShowResults(true);

                        }}

                        onFocus={() => {

                            if (search.trim()) {
                                setShowResults(true);
                            }

                        }}

                        placeholder="Search ocean intelligence..."

                        aria-label="Search ocean intelligence"

                        autoComplete="off"

                        ref={searchRef}
                    />


                    <button
                        type="button"
                        className="search-shortcut"
                        onClick={() => {

                            searchRef.current?.focus();

                        }}
                    >
                        Ctrl K
                    </button>

                </form>


                {/* =================================================
                    SEARCH RESULTS
                ================================================= */}

                {showResults &&
                    search.trim() !== "" && (

                        <div className="topbar-search-results">

                            {filteredPages.length > 0 ? (

                                <>

                                    <div className="search-results-title">
                                        Search results
                                    </div>


                                    {filteredPages.map(
                                        (page) => {

                                            const Icon =
                                                page.icon;


                                            return (

                                                <button
                                                    key={
                                                        page.path
                                                    }

                                                    type="button"

                                                    className="search-result-item"

                                                    onClick={() =>
                                                        goToPage(
                                                            page.path
                                                        )
                                                    }
                                                >

                                                    <div className="search-result-icon">

                                                        <Icon
                                                            size={18}
                                                        />

                                                    </div>


                                                    <div className="search-result-content">

                                                        <strong>
                                                            {page.name}
                                                        </strong>

                                                        <span>
                                                            {
                                                                page.description
                                                            }
                                                        </span>

                                                    </div>

                                                </button>

                                            );

                                        }
                                    )}

                                </>

                            ) : (

                                <div className="search-no-results">

                                    <Search
                                        size={18}
                                    />

                                    <span>
                                        No matching page found
                                    </span>

                                </div>

                            )}

                        </div>

                    )}

            </div>


            {/* =================================================
                RIGHT SIDE
            ================================================= */}

            <div className="topbar-right">


                {/* =================================================
                    LIVE STATUS
                ================================================= */}

                <div className="topbar-live">

                    <span
                        className="topbar-live-dot"
                    />

                    <span>
                        Live Data
                    </span>

                </div>


                {/* =================================================
                    USER
                ================================================= */}

                <div
                    className="topbar-user"

                    onClick={() =>
                        navigate("/profile")
                    }

                    role="button"

                    tabIndex={0}

                    onKeyDown={(event) => {

                        if (
                            event.key === "Enter" ||
                            event.key === " "
                        ) {

                            navigate(
                                "/profile"
                            );

                        }

                    }}
                >

                    <div className="topbar-avatar">

                        {firstLetter}

                    </div>


                    <div className="topbar-user-info">

                        <strong>
                            {fullName}
                        </strong>

                        <span>
                            {getRoleName()}
                        </span>

                    </div>


                    <ChevronDown
                        size={16}
                        className="topbar-chevron"
                    />

                </div>

            </div>

        </header>

    );

};


export default Topbar;