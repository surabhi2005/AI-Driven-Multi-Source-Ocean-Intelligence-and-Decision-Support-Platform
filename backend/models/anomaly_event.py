from extensions import db


class AnomalyEvent(db.Model):

    __tablename__ = "anomaly_events"

    id               = db.Column(db.Integer, primary_key=True)
    time             = db.Column(db.DateTime, index=True)
    latitude         = db.Column(db.Float, nullable=False)
    longitude        = db.Column(db.Float, nullable=False)
    anomaly_type     = db.Column(db.String(100), index=True)
    severity         = db.Column(db.String(20), index=True)
    confidence       = db.Column(db.String(20))
    model_agreement  = db.Column(db.String(20))
    validation_score = db.Column(db.Float)
    source           = db.Column(db.String(20))   # isolation_forest / dbscan / both

    def __repr__(self):
        return (
            f"<AnomalyEvent lat={self.latitude} lon={self.longitude} "
            f"type={self.anomaly_type} severity={self.severity}>"
        )
