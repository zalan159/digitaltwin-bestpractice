import asyncio
import os
import signal
from typing import Optional

from .config import AppConfig
from .mqtt_client import MqttSubscriber
from .stores import InfluxStore, MongoStore, PgStore


async def main() -> None:
    config = AppConfig.from_env()

    influx_store: Optional[InfluxStore] = None
    mongo_store: Optional[MongoStore] = None
    if config.influx_enabled:
        influx_store = InfluxStore(
            url=config.influx_url,
            token=config.influx_token,
            org=config.influx_org,
            bucket=config.influx_bucket,
        )
    if config.mongo_enabled:
        mongo_store = MongoStore(
            uri=config.mongo_uri,
            database=config.mongo_database,
            collection=config.mongo_collection,
        )
    pg_store: Optional[PgStore] = None
    if config.pg_enabled:
        pg_store = PgStore(
            host=config.pg_host,
            port=config.pg_port,
            user=config.pg_user,
            password=config.pg_password,
            database=config.pg_database,
            sslmode=config.pg_sslmode,
        )

    subscriber = MqttSubscriber(
        host=config.mqtt_host,
        port=config.mqtt_port,
        username=config.mqtt_username,
        password=config.mqtt_password,
        topic=config.mqtt_topic,
        influx_store=influx_store,
        mongo_store=mongo_store,
        pg_store=pg_store,
        client_id_prefix=config.mqtt_client_id_prefix,
        use_tls=config.mqtt_use_tls,
    )

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    def _handle_stop(*_: object) -> None:
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _handle_stop)
        except NotImplementedError:
            pass

    await subscriber.start()
    await stop_event.wait()
    await subscriber.stop()


if __name__ == "__main__":
    try:
        import uvloop  # type: ignore

        uvloop.install()
    except Exception:
        pass
    asyncio.run(main())


