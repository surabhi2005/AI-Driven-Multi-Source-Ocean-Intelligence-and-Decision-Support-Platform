from flask import Flask
from flask_cors import CORS

from config import Config
from extensions import db, bcrypt, jwt

# Import Models
from models import User, OceanPrediction, ValidatedAnomaly, AnomalyEvent, OceanSummary, MarineAlert, MarineZone

# Import Blueprints
from routes import (
    auth_bp,
    dashboard_bp,
    predictions_bp,
    ocean_bp,
    anomalies_bp,
    risk_bp,
    authority_bp,
)


# Create Flask App
app = Flask(__name__)

# Load Configuration
app.config.from_object(Config)

# ============================================================
# Create PostgreSQL Database if it does not exist
# ============================================================

try:
    Config.create_database_if_not_exists()
except Exception as e:
    print("❌ Database Initialization Error")
    print(e)
    raise


# Initialize Extensions
db.init_app(app)
bcrypt.init_app(app)
jwt.init_app(app)
CORS(app)


# Register Blueprints
app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")
app.register_blueprint(predictions_bp, url_prefix="/api/predictions")
app.register_blueprint(ocean_bp, url_prefix="/api/ocean")
app.register_blueprint(anomalies_bp, url_prefix="/api/anomalies")
app.register_blueprint(risk_bp, url_prefix="/api/risk")
app.register_blueprint(authority_bp, url_prefix="/api/authority")



# Home Route
@app.route("/")
def home():
    return {
        "success": True,
        "message": "🌊 Ocean Intelligence Backend Running"
    }


# ============================================================
# Create tables if they don't exist
# ============================================================

with app.app_context():
    try:
        db.create_all()
        print("✅ Database connected successfully")
        print("✅ Existing tables checked / Missing tables created")
    except Exception as e:
        print("❌ Database Error")
        print(e)
        raise


# Run Server
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )