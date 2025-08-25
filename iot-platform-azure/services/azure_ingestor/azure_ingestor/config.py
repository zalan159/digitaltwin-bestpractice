import os
from dataclasses import dataclass


@dataclass
class AppConfig:
    # Azure IoT Hub (Event Hubs 兼容) 连接
    event_hubs_conn_str: str
    event_hub_name: str | None
    consumer_group: str

    # Influx
    influx_url: str
    influx_token: str
    influx_org: str
    influx_bucket: str
    influx_enabled: bool

    # Mongo
    mongo_uri: str
    mongo_database: str
    mongo_collection: str
    mongo_enabled: bool

    @staticmethod
    def _get_bool(name: str, default: bool) -> bool:
        v = os.getenv(name)
        if v is None:
            return default
        return v.strip().lower() in {"1", "true", "yes", "y", "on"}

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            event_hubs_conn_str=os.getenv("EVENT_HUBS_CONN_STR", ""),
            event_hub_name=os.getenv("EVENT_HUB_NAME"),
            consumer_group=os.getenv("EVENT_HUB_CONSUMER_GROUP", "$Default"),

            influx_url=os.getenv("INFLUX_URL", "http://influxdb:8086"),
            influx_token=os.getenv("INFLUX_TOKEN", "dev-token"),
            influx_org=os.getenv("INFLUX_ORG", "dev-org"),
            influx_bucket=os.getenv("INFLUX_BUCKET", "dev-bucket"),
            influx_enabled=cls._get_bool("INFLUX_ENABLED", True),

            mongo_uri=os.getenv("MONGO_URI", "mongodb://mongodb:27017"),
            mongo_database=os.getenv("MONGO_DATABASE", "iot"),
            mongo_collection=os.getenv("MONGO_COLLECTION", "telemetry"),
            mongo_enabled=cls._get_bool("MONGO_ENABLED", True),
        )


