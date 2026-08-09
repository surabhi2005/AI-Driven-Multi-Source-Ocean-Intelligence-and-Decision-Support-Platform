from extensions import db


class ValidatedAnomaly(db.Model):

    __tablename__ = "validated_anomalies"

    id                           = db.Column(db.Integer, primary_key=True)
    time                         = db.Column(db.DateTime, index=True)
    latitude                     = db.Column(db.Float, nullable=False)
    longitude                    = db.Column(db.Float, nullable=False)
    data_quality_level           = db.Column(db.String(20))

    # Isolation Forest
    isolation_forest_score       = db.Column(db.Float)
    isolation_forest_anomaly     = db.Column(db.SmallInteger)
    isolation_forest_strength    = db.Column(db.Float)
    isolation_forest_severity    = db.Column(db.String(20))
    isolation_forest_type        = db.Column(db.String(100))
    isolation_forest_confidence  = db.Column(db.String(20))

    # DBSCAN
    dbscan_cluster               = db.Column(db.Integer)
    dbscan_anomaly               = db.Column(db.SmallInteger)
    dbscan_distance              = db.Column(db.Float)
    dbscan_severity              = db.Column(db.String(20))
    dbscan_anomaly_type          = db.Column(db.String(100))

    # Validated
    model_agreement              = db.Column(db.String(20))
    validated_anomaly            = db.Column(db.SmallInteger, index=True)
    validated_anomaly_confidence = db.Column(db.String(20))
    validated_anomaly_severity   = db.Column(db.String(20), index=True)
    validated_anomaly_type       = db.Column(db.String(100))
    validation_score             = db.Column(db.Float)

    def __repr__(self):
        return (
            f"<ValidatedAnomaly lat={self.latitude} lon={self.longitude} "
            f"validated={self.validated_anomaly} severity={self.validated_anomaly_severity}>"
        )
