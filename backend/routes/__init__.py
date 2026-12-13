from .auth import auth_bp
from .dashboard import dashboard_bp
from .predictions import predictions_bp
from .ocean import ocean_bp
from .anomalies import anomalies_bp
from .risk import risk_bp
from .authority import authority_bp


__all__ = [
    "auth_bp",
    "dashboard_bp",
    "predictions_bp",
    "ocean_bp",
    "anomalies_bp",
    "risk_bp",
    "authority_bp",
]