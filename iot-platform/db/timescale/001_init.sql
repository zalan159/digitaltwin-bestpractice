CREATE EXTENSION IF NOT EXISTS timescaledb;

-- 基础表（ingestor 会确保存在，这里提供初始化与索引）
CREATE TABLE IF NOT EXISTS telemetry (
    ts timestamptz NOT NULL,
    topic text NOT NULL,
    measurement text NOT NULL,
    tags jsonb,
    fields jsonb
);

SELECT create_hypertable('telemetry', 'ts', if_not_exists => TRUE);

CREATE INDEX IF NOT EXISTS idx_telemetry_ts ON telemetry (ts DESC);
CREATE INDEX IF NOT EXISTS idx_telemetry_topic ON telemetry (topic);
CREATE INDEX IF NOT EXISTS idx_telemetry_measurement ON telemetry (measurement);
