"""仅检索公开网页片段，结果需由推荐智能体核验。"""
from typing import Annotated

import httpx
from pydantic import BaseModel, Field, validate_call

from app import config


class SearchHit(BaseModel):
    title: str
    url: str
    content: str
    score: float = 0


class TavilyService:
    def __init__(self, key: str | None = None):
        self.key = config.TAVILY_API_KEY if key is None else key

    @validate_call
    def search(self, query: Annotated[str, Field(min_length=1, max_length=400)]) -> list[SearchHit]:
        if not self.key:
            raise RuntimeError("Tavily 未配置")
        response = httpx.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {self.key}"},
            json={"query": query, "search_depth": "basic", "max_results": 5},
            timeout=20,
        )
        response.raise_for_status()
        results = response.json()["results"]
        return [SearchHit.model_validate(row) for row in results[:5]
                if row.get("content") and str(row.get("url")).startswith(("https://", "http://"))]
