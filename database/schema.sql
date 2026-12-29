-- Ocean Hazard Analytics Database Schema
-- PostgreSQL 14+ (idempotent with IF NOT EXISTS)

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE CHECK (email = LOWER(email)),
    password_hash VARCHAR(255) NOT NULL,
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_password_reset_tokens_user_id ON password_reset_tokens(user_id);

CREATE TABLE IF NOT EXISTS reports (
    id SERIAL PRIMARY KEY,
    source VARCHAR(24) NOT NULL CHECK (source IN ('manual', 'twitter', 'reddit', 'news', 'sms', 'live')),
    title VARCHAR(255) NOT NULL CHECK (char_length(title) >= 3 AND char_length(title) <= 255),
    body TEXT NOT NULL,
    hazard_type VARCHAR(32) NOT NULL CHECK (hazard_type IN ('oil_spill', 'flooding', 'storm_surge', 'tsunami')),
    severity INTEGER NOT NULL CHECK (severity >= 1 AND severity <= 5),
    sentiment DOUBLE PRECISION NULL CHECK (sentiment IS NULL OR (sentiment >= -1.0 AND sentiment <= 1.0)),
    lat DOUBLE PRECISION NULL CHECK (lat IS NULL OR (lat >= -90.0 AND lat <= 90.0)),
    lng DOUBLE PRECISION NULL CHECK (lng IS NULL OR (lng >= -180.0 AND lng <= 180.0)),
    location_name VARCHAR(255) NULL,
    created_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_reports_hazard_type ON reports(hazard_type);
CREATE INDEX IF NOT EXISTS idx_reports_created_at ON reports(created_at DESC);

CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    title VARCHAR(120) NOT NULL CHECK (char_length(title) >= 3 AND char_length(title) <= 120),
    message TEXT NOT NULL,
    hazard_type VARCHAR(32) NULL CHECK (hazard_type IS NULL OR hazard_type IN ('oil_spill', 'flooding', 'storm_surge', 'tsunami')),
    severity INTEGER NOT NULL CHECK (severity >= 1 AND severity <= 5),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_alerts_is_active ON alerts(is_active);
CREATE INDEX IF NOT EXISTS idx_alerts_created_at ON alerts(created_at DESC);

CREATE TABLE IF NOT EXISTS live_events (
    id SERIAL PRIMARY KEY,
    external_id VARCHAR(255) NOT NULL UNIQUE,
    source VARCHAR(24) NOT NULL CHECK (source IN ('usgs', 'gdacs', 'noaa')),
    event_type VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    lat DOUBLE PRECISION NOT NULL CHECK (lat >= -90.0 AND lat <= 90.0),
    lng DOUBLE PRECISION NOT NULL CHECK (lng >= -180.0 AND lng <= 180.0),
    magnitude DOUBLE PRECISION NULL,
    severity INTEGER NOT NULL CHECK (severity >= 1 AND severity <= 5),
    issued_at TIMESTAMPTZ NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_live_events_issued_at ON live_events(issued_at DESC);

CREATE TABLE IF NOT EXISTS sms_messages (
    id SERIAL PRIMARY KEY,
    phone_masked VARCHAR(32) NOT NULL,
    raw_text VARCHAR(300) NOT NULL,
    parsed_hazard VARCHAR(32) NULL,
    status VARCHAR(24) NOT NULL CHECK (status IN ('processed', 'pending', 'urgent', 'alerted')),
    report_id INTEGER NULL REFERENCES reports(id) ON DELETE SET NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_sms_messages_received_at ON sms_messages(received_at DESC);
