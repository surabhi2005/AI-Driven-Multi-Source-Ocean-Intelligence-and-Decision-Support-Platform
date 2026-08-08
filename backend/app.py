from flask import Flask
from flask_cors import CORS

from config import Config
from extensions import db, bcrypt, jwt

# Import Models
from models import User

# Import Blueprints
from routes import auth_bp, dashboard_bp


# Create Flask App
app = Flask(__name__)

# Load Configuration
app.config.from_object(Config)

# Initialize Extensions
db.init_app(app)
bcrypt.init_app(app)
jwt.init_app(app)
CORS(app)


# Register Blueprints
app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")


# Home Route
@app.route("/")
def home():
    return {
        "success": True,
        "message": "🌊 Ocean Intelligence Backend Running"
    }


# Create tables if they don't exist
with app.app_context():
    try:
        db.create_all()
        print("✅ Database connected successfully")
        print("✅ Existing tables checked / Missing tables created")
    except Exception as e:
        print("❌ Database Error")
        print(e)


# Run Server
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )