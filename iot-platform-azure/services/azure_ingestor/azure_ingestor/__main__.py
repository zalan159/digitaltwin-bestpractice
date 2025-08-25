import asyncio
import time
from typing import Optional

import orjson
from azure.eventhub.aio import EventHubConsumerClient

from .config import AppConfig
from .stores import InfluxStore, MongoStore


async def process_event(partition_context, event):
    # 占位，实际回调在 main 中闭包实现
    pass


async def main() -> None:
    cfg = AppConfig.from_env()
    influx: Optional[InfluxStore] = None
    mongo: Optional[MongoStore] = None
    if cfg.influx_enabled:
        influx = InfluxStore(cfg.influx_url, cfg.influx_token, cfg.influx_org, cfg.influx_bucket)
    if cfg.mongo_enabled:
        mongo = MongoStore(cfg.mongo_uri, cfg.mongo_database, cfg.mongo_collection)

    assert cfg.event_hubs_conn_str, "EVENT_HUBS_CONN_STR 必填（IoT Hub 的 Event Hubs 兼容连接串）"

    async def on_event(partition_context, event):
        try:
            body = event.body_as_str(encoding="utf-8")
            payload = orjson.loads(body)
        except Exception:
            await partition_context.update_checkpoint(event)
            return

        ts_ns = int(time.time() * 1e9)

        if mongo is not None:
            try:
                mongo.write_document({
                    "partition": partition_context.partition_id,
                    "system_props": dict(event.system_properties or {}),
                    "payload": payload,
                    "ts": ts_ns,
                })
            except Exception:
                pass

        if influx is not None and isinstance(payload, dict):
            measurement = payload.get("measurement", "telemetry")
            tags = payload.get("tags", {}) if isinstance(payload.get("tags"), dict) else {}
            fields = payload.get("fields", {}) if isinstance(payload.get("fields"), dict) else {}
            if fields:
                try:
                    influx.write_point(measurement, tags, fields, ts_ns)
                except Exception:
                    pass

        await partition_context.update_checkpoint(event)

    client = EventHubConsumerClient.from_connection_string(
        conn_str=cfg.event_hubs_conn_str,
        consumer_group=cfg.consumer_group,
        eventhub_name=cfg.event_hub_name,
    )

    async with client:
        await client.receive(on_event=on_event, starting_position="-1")


if __name__ == "__main__":
    try:
        import uvloop  # type: ignore
        uvloop.install()
    except Exception:
        pass
    asyncio.run(main())


