CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.CMEAnalysis (
    id INTEGER PRIMARY KEY,
    time21_5 TIMESTAMP WITH TIME ZONE,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    halfAngle DOUBLE PRECISION,
    speed DOUBLE PRECISION,
    CMEType VARCHAR(2),
    speedMeasuredAtHeight DOUBLE PRECISION,
    featureCode VARCHAR(3)

    latitude DOUBLE PRECISION
        CHECK (latitude BETWEEN -90 AND 90),

    longitude DOUBLE PRECISION
        CHECK (longitude BETWEEN -180 AND 180),

    CONSTRAINT speed_value
        CHECK  (
            speed >= 0
            AND speedMeasuredAtHeight >= 0
        )
);