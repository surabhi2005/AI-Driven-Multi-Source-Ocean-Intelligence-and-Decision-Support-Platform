from extensions import db


class OceanSummary(db.Model):

    __tablename__ = "ocean_summary"

    id                    = db.Column(db.Integer, primary_key=True)
    date                  = db.Column(db.Date, index=True)
    latitude              = db.Column(db.Float, nullable=False)
    longitude             = db.Column(db.Float, nullable=False)

    # SST
    avg_sst               = db.Column(db.Float)
    min_sst               = db.Column(db.Float)
    max_sst               = db.Column(db.Float)
    avg_sst_anomaly       = db.Column(db.Float)

    # Wave
    avg_wave_height       = db.Column(db.Float)
    max_wave_height       = db.Column(db.Float)

    # Wind
    avg_wind_speed        = db.Column(db.Float)
    max_wind_speed        = db.Column(db.Float)

    # Anomaly counts
    total_anomalies       = db.Column(db.Integer)
    validated_anomalies   = db.Column(db.Integer)
    extreme_anomalies     = db.Column(db.Integer)

    # Data quality
    data_quality_level    = db.Column(db.String(20))
    record_count          = db.Column(db.Integer)

    def __repr__(self):
        return (
            f"<OceanSummary date={self.date} lat={self.latitude} "
            f"lon={self.longitude} anomalies={self.total_anomalies}>"
        )
