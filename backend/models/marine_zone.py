from extensions import db
from datetime import datetime


class MarineZone(db.Model):

    __tablename__ = "marine_zones"

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(150), nullable=False)
    zone_type   = db.Column(db.String(50),  nullable=False)   # FISHING / SHIPPING / RESTRICTED / GENERAL
    status      = db.Column(db.String(20),  nullable=False, default="OPEN")  # OPEN / CAUTION / RESTRICTED / CLOSED
    lat_min     = db.Column(db.Float,       nullable=False)
    lat_max     = db.Column(db.Float,       nullable=False)
    lon_min     = db.Column(db.Float,       nullable=False)
    lon_max     = db.Column(db.Float,       nullable=False)
    description = db.Column(db.Text,        nullable=True)
    created_at  = db.Column(db.DateTime,    default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime,    default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by  = db.Column(db.String(100), nullable=True)

    def to_dict(self):
        return {
            "id":          self.id,
            "name":        self.name,
            "zone_type":   self.zone_type,
            "status":      self.status,
            "lat_min":     self.lat_min,
            "lat_max":     self.lat_max,
            "lon_min":     self.lon_min,
            "lon_max":     self.lon_max,
            "description": self.description,
            "created_at":  self.created_at.isoformat() if self.created_at else None,
            "updated_at":  self.updated_at.isoformat() if self.updated_at else None,
            "created_by":  self.created_by,
        }
