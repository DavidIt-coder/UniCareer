"""校招宝官方开放接口。保留每条结果的站内链接和引用参数。"""
import re
from typing import Annotated, Literal
from urllib.parse import urlsplit

import httpx
from pydantic import Field, validate_call

from app.models.career import Text


class CampusUnavailable(RuntimeError):
    """招聘服务当前不可用。"""


def normalize(row: dict) -> dict:
    job_id = str(row["id"])
    url = row.get("url")
    if url:
        parts = urlsplit(url)
        if (parts.scheme != "https" or parts.netloc != "xiaozhaobao.com.cn"
                or parts.path.rstrip("/") != f"/job/{job_id}"):
            raise ValueError("岗位链接与来源不符")
    position = row.get("position") or row.get("title") or ""
    jd = row.get("jd")
    data = {"id": job_id, "source_url": url, "title": position[:500],
            "company": row.get("company"), "city": row.get("city") or "",
            "salary": row.get("salary"), "jd": jd, "batch": row.get("batch"),
            "publish_date": row.get("publish_date"),
            "grad_year": str(row.get("grad_year") or "") or None,
            "deadline": row.get("deadline"), "address": row.get("address"),
            "attendance": row.get("attendance"), "work_mode": row.get("work_mode"),
            "requirement": (row.get("requirement") or row.get("summary") or "")[:500]}
    # 同一公告可能列出多个岗位，不能把某一职位的条款直接套给其他职位。
    if jd and not re.search("[、，,；;]", position):
        for field, label in [("address", "办公地址|工作地址"), ("attendance", "出勤要求|每周出勤"),
                             ("salary", "实习薪资|薪资待遇|薪资")]:
            match = re.search(rf"(?:^|\n)\s*(?:{label})\s*[:：]\s*([^\n；;。]{{1,120}})", jd)
            if match and not data[field]:
                data[field] = match[1].strip()
        mode = re.findall(r"(?:工作方式|办公方式|实习方式)\s*[:：]\s*(线上|线下|混合)", jd)
        if len(set(mode)) == 1 and not data["work_mode"]:
            data["work_mode"] = mode[0]
    if data["address"] and not data["work_mode"]:
        data["work_mode"] = "线下"
    return {k: v for k, v in data.items() if v not in (None, "")}


class CampusService:
    base = "https://xiaozhaobao.com.cn/api/open/v1/jobs"

    def _get(self, path: str, **params) -> dict:
        response = httpx.get(self.base + path, params=params, timeout=15)
        if response.status_code in (403, 429, 503):
            raise CampusUnavailable("校招宝暂不可用或已限流")
        response.raise_for_status()
        return response.json()

    @validate_call
    def search_jobs(self, *, q: Text, city: str = "", education: str = "",
                    work_type: Literal["实习", "兼职", "不限"] = "不限",
                    limit: Annotated[int, Field(ge=1, le=20)] = 20) -> list[dict]:
        params = {"q": q, "size": limit, "sort": "quality"}
        if city and city not in {"不限", "线上", "远程", "全国"}:
            params["city"] = city
        if education in {"本科", "硕士", "博士"}:
            params["education"] = education
        if work_type == "实习":
            params["batch"] = "实习"
        rows = self._get("", **params)["results"]
        if not isinstance(rows, list):
            raise ValueError("校招宝搜索结果格式异常")
        valid = []
        for row in rows[:limit]:
            try:
                if not isinstance(row, dict):
                    continue
                item = normalize(row)
                if item["id"].isdigit() and item.get("title") and isinstance(item.get("city", ""), str):
                    valid.append(item)
            except (KeyError, ValueError, TypeError, AttributeError):
                continue
        if rows and not valid:
            raise ValueError("校招宝搜索结果缺少有效岗位")
        return valid

    search_campus_jobs = search_jobs

    @validate_call
    def get_job_detail(self, job_id: Annotated[str, Field(pattern=r"^[0-9]+$")]) -> dict:
        return normalize(self._get("/" + job_id)["result"])
