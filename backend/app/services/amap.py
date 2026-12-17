"""高德 Web 服务，保留 citycode 的前导零。"""
from typing import Annotated

import httpx
from pydantic import Field, validate_call

from app import config
from app.models.career import Commute, Location, Place, Text

CityCode = Annotated[str, Field(pattern=r"^\d{3,4}$")]


def _place(row: dict, label: str) -> Place | None:
    try:
        lon, lat = row["location"].split(",")
        return Place(name=row.get("name") or label,
                     address=row.get("formatted_address") or row.get("address") or label,
                     citycode=row["citycode"], location=Location(longitude=lon, latitude=lat))
    except (AttributeError, KeyError, TypeError, ValueError):
        return None


class AmapService:
    def __init__(self, key: str | None = None):
        self.key = config.AMAP_WEB_KEY if key is None else key

    def _get(self, path: str, **params) -> dict:
        if not self.key:
            raise RuntimeError("高德地图未配置")
        try:
            response = httpx.get("https://restapi.amap.com/" + path,
                                 params={**params, "key": self.key}, timeout=15)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError:
            # 异常中的完整 URL 含有 key，不向上游暴露。
            raise RuntimeError("高德请求失败") from None
        if str(data.get("status")) != "1":
            raise RuntimeError(f"高德业务错误 {data.get('infocode', 'unknown')}")
        return data

    @validate_call
    def geocode(self, address: Text, city: str = "") -> Place | None:
        rows = self._get("v3/geocode/geo", address=address, city=city)["geocodes"]
        if len(rows) != 1 or rows[0].get("level") in {"国家", "省", "市", "区县", "乡镇", "街道"}:
            return None
        return _place(rows[0], address)

    @validate_call
    def search_poi(self, keywords: Text, city: Text) -> list[Place]:
        rows = self._get("v3/place/text", keywords=keywords, city=city, citylimit="true",
                         offset=10, extensions="all")["pois"]
        return [item for row in rows if (item := _place(row, keywords))]

    @validate_call
    def plan_transit(self, origin: Location, destination: Location,
                     origin_citycode: CityCode, destination_citycode: CityCode) -> Commute:
        data = self._get(
            "v5/direction/transit/integrated",
            origin=f"{origin.longitude},{origin.latitude}",
            destination=f"{destination.longitude},{destination.latitude}",
            city1=origin_citycode, city2=destination_citycode, strategy=0, show_fields="cost",
        )
        routes = (data.get("route") or {}).get("transits") or []
        if not routes:
            raise RuntimeError("未找到公交路线")
        plan = routes[0]
        seconds = (plan.get("cost") or {}).get("duration", plan.get("duration"))
        meters = plan.get("distance")
        return Commute(origin_location=origin, destination_location=destination,
                       distance_km=float(meters) / 1000 if meters not in (None, "", []) else None,
                       duration_minutes=float(seconds) / 60 if seconds not in (None, "", []) else None)
