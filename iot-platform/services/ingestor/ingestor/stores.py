from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Mapping, Any, Optional

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from pymongo import MongoClient
import psycopg2
from psycopg2.extras import execute_values


@dataclass
class InfluxStore:
    url: str
    token: str
    org: str
    bucket: str

    def __post_init__(self) -> None:
        self._client = InfluxDBClient(url=self.url, token=self.token, org=self.org)
        self._write_api = self._client.write_api(write_options=SYNCHRONOUS)

    def write_point(
        self,
        measurement: str,
        tags: Mapping[str, str] | None,
        fields: Mapping[str, Any],
        timestamp_ns: int,
    ) -> None:
        point = Point(measurement).time(timestamp_ns, write_precision=WritePrecision.NS)
        if tags:
            for k, v in tags.items():
                point = point.tag(str(k), str(v))
        for k, v in fields.items():
            # InfluxDB requires numeric/boolean/string fields; cast cautiously
            point = point.field(str(k), v)
        self._write_api.write(bucket=self.bucket, org=self.org, record=point)


@dataclass
class MongoStore:
    uri: str
    database: str
    collection: str

    def __post_init__(self) -> None:
        self._client = MongoClient(self.uri)
        self._coll = self._client[self.database][self.collection]

    def write_document(self, document: Dict[str, Any]) -> None:
        self._coll.insert_one(document)


@dataclass
class PgStore:
    host: str
    port: int
    user: str
    password: str
    database: str
    sslmode: Optional[str] = None

    def __post_init__(self) -> None:
        dsn = (
            f"host={self.host} port={self.port} user={self.user} password={self.password} dbname={self.database}"
        )
        if self.sslmode:
            dsn += f" sslmode={self.sslmode}"
        self._conn = psycopg2.connect(dsn)
        self._conn.autocommit = True
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                """
                create table if not exists telemetry (
                    ts timestamptz not null,
                    topic text not null,
                    measurement text not null,
                    tags jsonb,
                    fields jsonb
                );
                """
            )
            # 可按需创建 hypertable（TimescaleDB）
            cur.execute(
                """
                do $$
                begin
                    if not exists (
                        select 1 from information_schema.tables where table_schema='public' and table_name='telemetry'
                    ) then
                        null; -- 已在上方创建
                    end if;
                    perform exists(select * from pg_extension where extname='timescaledb');
                    if found then
                        perform create_hypertable('telemetry', 'ts', if_not_exists => true);
                    end if;
                end
                $$;
                """
            )

    def write_row(
        self,
        ts_ns: int,
        topic: str,
        measurement: str,
        tags: Mapping[str, Any] | None,
        fields: Mapping[str, Any] | None,
    ) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                "insert into telemetry(ts, topic, measurement, tags, fields) values (to_timestamp(%s/1e9), %s, %s, %s::jsonb, %s::jsonb)",
                (ts_ns, topic, measurement, psycopg2.extras.Json(tags or {}), psycopg2.extras.Json(fields or {})),
            )


