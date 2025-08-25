import os
from dataclasses import dataclass


@dataclass
class AppConfig:
    mqtt_host: str
    mqtt_port: int
    mqtt_username: str | None
    mqtt_password: str | None
    mqtt_topic: str
    mqtt_client_id_prefix: str
    mqtt_use_tls: bool

    influx_enabled: bool
    influx_url: str
    influx_token: str
    influx_org: str
    influx_bucket: str

    mongo_enabled: bool
    mongo_uri: str
    mongo_database: str
    mongo_collection: str

    pg_enabled: bool
    pg_host: str
    pg_port: int
    pg_user: str
    pg_password: str
    pg_database: str
    pg_sslmode: str | None

    @staticmethod
    def _get_bool(name: str, default: bool) -> bool:
        val = os.getenv(name)
        if val is None:
            return default
        return val.strip().lower() in {"1", "true", "yes", "y", "on"}

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            mqtt_host=os.getenv("MQTT_HOST", "emqx"),
            mqtt_port=int(os.getenv("MQTT_PORT", "1883")),
            mqtt_username=os.getenv("MQTT_USERNAME"),
            mqtt_password=os.getenv("MQTT_PASSWORD"),
            mqtt_topic=os.getenv("MQTT_TOPIC", "sensors/+/telemetry"),
            mqtt_client_id_prefix=os.getenv("MQTT_CLIENT_ID_PREFIX", "ingestor"),
            mqtt_use_tls=cls._get_bool("MQTT_USE_TLS", False),

            influx_enabled=cls._get_bool("INFLUX_ENABLED", True),
            influx_url=os.getenv("INFLUX_URL", "http://influxdb:8086"),
            influx_token=os.getenv("INFLUX_TOKEN", "dev-token"),
            influx_org=os.getenv("INFLUX_ORG", "dev-org"),
            influx_bucket=os.getenv("INFLUX_BUCKET", "dev-bucket"),

            mongo_enabled=cls._get_bool("MONGO_ENABLED", True),
            mongo_uri=os.getenv("MONGO_URI", "mongodb://mongodb:27017"),
            mongo_database=os.getenv("MONGO_DATABASE", "iot"),
            mongo_collection=os.getenv("MONGO_COLLECTION", "telemetry"),

            pg_enabled=cls._get_bool("PG_ENABLED", False),
            pg_host=os.getenv("PG_HOST", "timescaledb"),
            pg_port=int(os.getenv("PG_PORT", "5432")),
            pg_user=os.getenv("PG_USER", os.getenv("PG_SUPERUSER", "postgres")),
            pg_password=os.getenv("PG_PASSWORD", os.getenv("PG_SUPERPASS", "postgres")),
            pg_database=os.getenv("PG_DATABASE", os.getenv("PG_DB", "iot")),
            pg_sslmode=os.getenv("PG_SSLMODE"),
        )


