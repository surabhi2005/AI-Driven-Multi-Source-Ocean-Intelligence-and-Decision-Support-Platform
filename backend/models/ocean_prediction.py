from extensions import db


class OceanPrediction(db.Model):

    __tablename__ = "ocean_predictions"

    id                 = db.Column(db.Integer, primary_key=True)
    origin_time        = db.Column(db.DateTime)
    time               = db.Column(db.DateTime, index=True)
    latitude           = db.Column(db.Float, nullable=False)
    longitude          = db.Column(db.Float, nullable=False)
    sst_current        = db.Column(db.Float)
    sst_actual         = db.Column(db.Float)
    sst_predicted      = db.Column(db.Float)
    prediction_horizon = db.Column(db.Integer, index=True)
    prediction_error   = db.Column(db.Float)
    model_name         = db.Column(db.String(50))
    confidence         = db.Column(db.Float)
    source             = db.Column(db.String(20), index=True)

    def __repr__(self):
        return (
            f"<OceanPrediction lat={self.latitude} lon={self.longitude} "
            f"h={self.prediction_horizon} src={self.source}>"
        )
