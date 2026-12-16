CREATE SCHEMA IF NOT EXISTS space_weather;

-- Entidade principal de eventos CME (Coronal Mass Ejection) da base DONKI.
CREATE TABLE IF NOT EXISTS space_weather.cme_events (
    event_id VARCHAR(50) PRIMARY KEY,
    associated_cme_id VARCHAR(100),
    associated_cme_start_time TIMESTAMP WITH TIME ZONE
);

-- Parâmetros cinemáticos e geométricos principais (relação 1:1 com cme_events).
CREATE TABLE IF NOT EXISTS space_weather.cme_physical (
    event_id VARCHAR(50) PRIMARY KEY REFERENCES space_weather.cme_events(event_id),
    time21_5 TIMESTAMP WITH TIME ZONE NOT NULL,
    -- Limites angulares de coordenadas solares/heliosféricas e meia-abertura do cone.
    latitude DOUBLE PRECISION NOT NULL
        CHECK (latitude BETWEEN -90 AND 90),
    longitude DOUBLE PRECISION NOT NULL
        CHECK (longitude BETWEEN -180 AND 180),
    half_angle DOUBLE PRECISION NOT NULL
        CHECK (half_angle BETWEEN 0 AND 180),
    speed DOUBLE PRECISION NOT NULL,
    speed_measured_at_height DOUBLE PRECISION,

    -- Garante não-negatividade para velocidades; NULL em speed_measured_at_height não viola o CHECK.
    CONSTRAINT speed_value
        CHECK (
            speed >= 0
            AND (speed_measured_at_height IS NULL OR speed_measured_at_height >= 0)
        )
);

-- Atributos morfológicos do evento CME (relação 1:1 com cme_events).
CREATE TABLE IF NOT EXISTS space_weather.cme_morphological (
    event_id VARCHAR(50) PRIMARY KEY REFERENCES space_weather.cme_events(event_id),
    cme_type VARCHAR(50) NOT NULL,
    feature_code VARCHAR(50)
);

-- Metadados de origem, links e registro temporal de submissão (relação 1:1 com cme_events).
CREATE TABLE IF NOT EXISTS space_weather.cme_metadata (
    event_id VARCHAR(50) PRIMARY KEY REFERENCES space_weather.cme_events(event_id),
    associated_cme_link TEXT,
    measurement_technique VARCHAR(50),
    image_type VARCHAR(50),
    note TEXT,
    link TEXT,
    submission_time TIMESTAMP WITH TIME ZONE
);

-- Anotações e versões associadas ao evento (relação 1:N com cme_events via event_id).
CREATE TABLE IF NOT EXISTS space_weather.cme_annotations (
    id INTEGER PRIMARY KEY,
    event_id VARCHAR(50),
    catalog_id VARCHAR(50),
    data_level VARCHAR(50),
    version_id INTEGER,

    FOREIGN KEY (event_id) REFERENCES space_weather.cme_events(event_id)
);

-- Acelera JOINs e buscas por event_id na relação 1:N (cme_events -> cme_annotations).
CREATE INDEX IF NOT EXISTS idx_cme_annotations_event_id
    ON space_wather.cme_annotations (event_id);

-- Tabela consolidada de atributos físicos e morfológicos do evento CME.
CREATE TABLE IF NOT EXISTS space_weather.cme_features (
    id VARCHAR(50) PRIMARY KEY REFERENCES space_weather.cme_events(event_id),
    time21_5 TIMESTAMP WITH TIME ZONE,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    half_angle DOUBLE PRECISION,
    speed DOUBLE PRECISION,
    cme_type VARCHAR(50),
    associated_cme_start_time TIMESTAMP WITH TIME ZONE,
    speed_measured_at_height DOUBLE PRECISION,
    feature_code VARCHAR(50),
);