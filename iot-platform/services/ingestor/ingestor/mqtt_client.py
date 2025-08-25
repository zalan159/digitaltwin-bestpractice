from __future__ import annotations

import asyncio
import ssl
import time
import uuid
from typing import Optional

import orjson
import paho.mqtt.client as mqtt

from .stores import InfluxStore, MongoStore, PgStore


class MqttSubscriber:
    def __init__(
        self,
        host: str,
        port: int,
        topic: str,
        username: Optional[str] = None,
        password: Optional[str] = None,
        influx_store: Optional[InfluxStore] = None,
        mongo_store: Optional[MongoStore] = None,
        pg_store: Optional[PgStore] = None,
        client_id_prefix: str = "ingestor",
        use_tls: bool = False,
    ) -> None:
        self.host = host
        self.port = port
        self.topic = topic
        self.username = username
        self.password = password
        self.influx_store = influx_store
        self.mongo_store = mongo_store
        self.pg_store = pg_store
        self.client_id = f"{client_id_prefix}-{uuid.uuid4().hex[:8]}"
        self.use_tls = use_tls

        self._client = mqtt.Client(client_id=self.client_id, clean_session=True)
        if self.username:
            self._client.username_pw_set(self.username, self.password)
        if self.use_tls:
            context = ssl.create_default_context()
            self._client.tls_set_context(context)
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message
        self._client.on_disconnect = self._on_disconnect

        self._loop = asyncio.get_event_loop()
        self._connected = asyncio.Event()

    async def start(self) -> None:
        self._client.connect_async(self.host, self.port, keepalive=60)
        self._client.loop_start()
        await asyncio.wait_for(self._connected.wait(), timeout=30)

    async def stop(self) -> None:
        try:
            self._client.unsubscribe(self.topic)
        except Exception:
            pass
        self._client.disconnect()
        self._client.loop_stop()

    # MQTT callbacks (run in paho thread)
    def _on_connect(self, client: mqtt.Client, userdata, flags, rc):  # type: ignore[no-untyped-def]
        if rc == 0:
            client.subscribe(self.topic, qos=1)
            self._loop.call_soon_threadsafe(self._connected.set)
        else:
            # trigger reconnect; paho handles retry by default with connect_async
            pass

    def _on_disconnect(self, client: mqtt.Client, userdata, rc):  # type: ignore[no-untyped-def]
        if rc != 0:
            # Unexpected disconnect; paho will auto-reconnect
            self._connected.clear()

    def _on_message(self, client: mqtt.Client, userdata, msg: mqtt.MQTTMessage):  # type: ignore[no-untyped-def]
        try:
            payload = orjson.loads(msg.payload)
        except Exception:
            return

        timestamp_ns = int(time.time() * 1e9)

        # Mongo write
        if self.mongo_store is not None:
            try:
                self.mongo_store.write_document({
                    "topic": msg.topic,
                    "payload": payload,
                    "ts": timestamp_ns,
                })
            except Exception:
                pass

        # Influx write (flat numeric fields only)
        if self.influx_store is not None:
            measurement = payload.get("measurement", "telemetry") if isinstance(payload, dict) else "telemetry"
            tags = payload.get("tags", {}) if isinstance(payload, dict) else {}
            fields = payload.get("fields", {}) if isinstance(payload, dict) else {}

            if isinstance(fields, dict) and fields:
                try:
                    self.influx_store.write_point(
                        measurement=measurement,
                        tags=tags,
                        fields=fields,
                        timestamp_ns=timestamp_ns,
                    )
                except Exception:
                    pass

        # PostgreSQL/Timescale write
        if self.pg_store is not None:
            measurement = payload.get("measurement", "telemetry") if isinstance(payload, dict) else "telemetry"
            tags = payload.get("tags", {}) if isinstance(payload, dict) else {}
            fields = payload.get("fields", {}) if isinstance(payload, dict) else {}
            try:
                self.pg_store.write_row(
                    ts_ns=timestamp_ns,
                    topic=msg.topic,
                    measurement=measurement,
                    tags=tags if isinstance(tags, dict) else {},
                    fields=fields if isinstance(fields, dict) else {},
                )
            except Exception:
                pass


