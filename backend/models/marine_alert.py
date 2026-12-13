from extensions import db
from datetime import datetime


class MarineAlert(db.Model):

    __tablename__ = "marine_alerts"

    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(200), nullable=False)
    severity    = db.Column(db.String(20),  nullable=False)   # LOW / MEDIUM / HIGH / EXTREME
    status      = db.Column(db.String(20),  nullable=False, default="ACTIVE")  # ACTIVE / RESOLVED
    latitude    = db.Column(db.Float,       nullable=True)
    longitude   = db.Column(db.Float,       nullable=True)
    description = db.Column(db.Text,        nullable=True)
    risk_score  = db.Column(db.Float,       nullable=True)
    created_at  = db.Column(db.DateTime,    default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime,    nullable=True)
    created_by  = db.Column(db.String(100), nullable=True)

    def to_dict(self):
        return {
            "id":          self.id,
            "title":       self.title,
            "severity":    self.severity,
            "status":      self.status,
            "latitude":    self.latitude,
            "longitude":   self.longitude,
            "description": self.description,
            "risk_score":  self.risk_score,
            "created_at":  self.created_at.isoformat() if self.created_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "created_by":  self.created_by,
        }
