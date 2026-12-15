DROP SCHEMA IF EXISTS space_weather CASCADE;

CREATE SCHEMA IF NOT EXISTS space_weather;

CREATE TABLE IF NOT EXISTS space_weather.cme_events (
    event_id VARCHAR(50) PRIMARY KEY,
    associated_cme_id VARCHAR(100),
    associated_cme_start_time TIMESTAMP WITH TIME ZONE
);

CREATE TABLE IF NOT EXISTS space_weather.cme_physical (
    event_id VARCHAR(50) PRIMARY KEY REFERENCES space_weather.cme_events(event_id),
    time21_5 TIMESTAMP WITH TIME ZONE NOT NULL,
    latitude DOUBLE PRECISION NOT NULL
        CHECK (latitude BETWEEN -90 AND 90),
    longitude DOUBLE PRECISION NOT NULL
        CHECK (longitude BETWEEN -180 AND 180),
    half_angle DOUBLE PRECISION NOT NULL
        CHECK (half_angle BETWEEN 0 AND 180),
    speed DOUBLE PRECISION NOT NULL,
    speed_measured_at_height DOUBLE PRECISION,

    CONSTRAINT speed_value
        CHECK (
            speed >= 0
            AND speed_measured_at_height >= 0
        )
);

CREATE TABLE IF NOT EXISTS space_weather.cme_morphological (
    event_id VARCHAR(50) PRIMARY KEY REFERENCES space_weather.cme_events(event_id),
    cme_type VARCHAR(50) NOT NULL,
    feature_code VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS space_weather.cme_metadata (
    event_id VARCHAR(50) PRIMARY KEY REFERENCES space_weather.cme_events(event_id),
    associated_cme_link TEXT,
    measurement_technique VARCHAR(50),
    image_type VARCHAR(50),
    note TEXT,
    link TEXT,
    submission_time TIMESTAMP WITH TIME ZONE
);

CREATE TABLE IF NOT EXISTS space_weather.cme_annotations (
    id SERIAL PRIMARY KEY,
    event_id VARCHAR(50),
    catalog_id VARCHAR(50),
    data_level VARCHAR(50),
    version_id INTEGER,

    FOREIGN KEY (event_id) REFERENCES space_weather.cme_events(event_id)
);

CREATE TABLE IF NOT EXISTS space_weather.cme_analysis (
    id VARCHAR(50) PRIMARY KEY REFERENCES space_weather.cme_events(event_id),
    time21_5 TIMESTAMP WITH TIME ZONE,
    latitude DOUBLE PRECISION
        CHECK (latitude BETWEEN -90 AND 90),
    longitude DOUBLE PRECISION
        CHECK (longitude BETWEEN -180 AND 180),
    half_angle DOUBLE PRECISION
        CHECK (half_angle BETWEEN 0 AND 180),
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