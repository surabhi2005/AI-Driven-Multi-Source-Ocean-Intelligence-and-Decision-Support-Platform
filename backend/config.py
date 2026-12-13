import os
from datetime import timedelta
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()


class Config:

    # ============================================================
    # Database Configuration
    # ============================================================

    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "ocean_platform")

    # ============================================================
    # Create PostgreSQL Database Automatically
    # ============================================================

    @staticmethod
    def create_database_if_not_exists():

        if not Config.DB_USER:
            raise ValueError("DB_USER is not configured in .env")

        if not Config.DB_NAME:
            raise ValueError("DB_NAME is not configured in .env")

        # Prevent invalid database names from being inserted
        # into the CREATE DATABASE statement.
        if not Config.DB_NAME.replace("_", "").isalnum():
            raise ValueError("Invalid database name")

        admin_url = URL.create(
            drivername="postgresql+psycopg2",
            username=Config.DB_USER,
            password=Config.DB_PASSWORD,
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            database="postgres"
        )

        engine = create_engine(
            admin_url,
            isolation_level="AUTOCOMMIT"
        )

        try:
            with engine.connect() as connection:

                result = connection.execute(
                    text(
                        "SELECT 1 FROM pg_database "
                        "WHERE datname = :database_name"
                    ),
                    {
                        "database_name": Config.DB_NAME
                    }
                )

                database_exists = result.scalar() is not None

                if not database_exists:

                    connection.execute(
                        text(
                            f'CREATE DATABASE "{Config.DB_NAME}"'
                        )
                    )

                    print(
                        f"✅ Database '{Config.DB_NAME}' "
                        "created successfully."
                    )

                else:
                    print(
                        f"✅ Database '{Config.DB_NAME}' "
                        "already exists."
                    )

        finally:
            engine.dispose()

    # ============================================================
    # SQLAlchemy Configuration
    # ============================================================

    password = quote_plus(DB_PASSWORD or "")

    SQLALCHEMY_DATABASE_URI = (
        f"postgresql+psycopg2://"
        f"{DB_USER}:{password}"
        f"@{DB_HOST}:{DB_PORT}"
        f"/{DB_NAME}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ============================================================
    # Flask Security
    # ============================================================

    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ALGORITHM = "HS256"

    # ============================================================
    # JWT Token Expiry
    # ============================================================

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=7)

    # Optional: Refresh Token Expiry
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)