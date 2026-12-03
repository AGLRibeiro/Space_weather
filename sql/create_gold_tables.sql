CREATE SCHEMA IF NOT EXISTS space_weather;

CREATE TABLE IF NOT EXISTS space_weather.CME_Analysis (
    id VARCHAR(50) PRIMARY KEY,
    time21_5 TIMESTAMP WITH TIME ZONE,
    latitude DOUBLE PRECISION
        CHECK (latitude BETWEEN -90 AND 90),
    longitude DOUBLE PRECISION
        CHECK (longitude BETWEEN -180 AND 180),
    half_angle DOUBLE PRECISION,
    speed DOUBLE PRECISION,
    cme_type VARCHAR(10),
    associated_cme_start_time TIMESTAMP WITH TIME ZONE,
    speed_measured_at_height DOUBLE PRECISION,
    feature_code VARCHAR(10),

    CONSTRAINT speed_value
        CHECK  (
            speed >= 0
            AND speed_measured_at_height >= 0
        )
);

CREATE TABLE IF NOT EXISTS space_weather.CME_Annotations (
    id INTEGER PRIMARY KEY,
    associated_cme_id VARCHAR(50),
    measurement_technique VARCHAR(50),
    image_type VARCHAR(50),
    note TEXT,
    link TEXT,
    submission_time TIMESTAMP WITH TIME ZONE
);