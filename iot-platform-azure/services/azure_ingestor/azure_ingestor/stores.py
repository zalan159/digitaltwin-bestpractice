from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from pymongo import MongoClient


@dataclass
class InfluxStore:
    url: str
    token: str
    org: str
    bucket: str

    def __post_init__(self) -> None:
        self._client = InfluxDBClient(url=self.url, token=self.token, org=self.org)
        self._write_api = self._client.write_api(write_options=SYNCHRONOUS)

    def write_point(self, measurement: str, tags: Mapping[str, str] | None, fields: Mapping[str, Any], ts_ns: int) -> None:
        point = Point(measurement).time(ts_ns, write_precision=WritePrecision.NS)
        if tags:
            for k, v in tags.items():
                point = point.tag(str(k), str(v))
        for k, v in fields.items():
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

    def write_document(self, doc: dict) -> None:
        self._coll.insert_one(doc)


