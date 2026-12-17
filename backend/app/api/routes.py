from collections.abc import Callable
from typing import TypeVar

import httpx
from pydantic import ValidationError
from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.agents.job_search_agent import InvalidSearchPlan
from app.agents.dialogue import respond
from app.services.campus import CampusUnavailable
from app import config
from app.agents.planner import CareerPlanner
from app.models.career import (
    Answer, Conversation, Direction, Followup, Preparation, Profile, ProfileResult,
    Recommendation, Reply, SearchRequest, Selection, Student,
)
from app.services import llm
from app.services.attachments import extract


def reject_legacy_mode(demo: bool = False):
    if demo:
        raise HTTPException(409, "本地演示已移除，请刷新页面后确认是否使用模型。")


router = APIRouter(prefix="/api", dependencies=[Depends(reject_legacy_mode)])
planner = CareerPlanner()
T = TypeVar("T")


def execute(action: Callable[[CareerPlanner], T]) -> T:
    """只在 HTTP 边界转换错误，禁止失败后退回示例数据。"""
    if not llm.configured():
        raise HTTPException(503, "请先配置后端模型。")
    try:
        return action(planner)
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, "服务请求超时，请稍后重试。") from None
    except ValidationError as exc:
        if exc.title == "SearchPlan":
            raise HTTPException(502, "未能生成检索词，请勾选推荐方向或填写具体职位名。") from None
        raise HTTPException(502, "模型返回的数据格式有误，请重试。") from None
    except InvalidSearchPlan:
        raise HTTPException(502, "未能生成检索词，请勾选推荐方向或填写具体职位名。") from None
    except CampusUnavailable:
        raise HTTPException(503, "校招宝请求失败或岗位详情无法核实，请稍后重试。") from None
    except RuntimeError:
        raise HTTPException(503, "当前阶段所需服务不可用，请检查服务配置。") from None
    except (httpx.HTTPError, OSError, ValueError, KeyError, IndexError, TypeError):
        raise HTTPException(502, "上游请求失败或返回的数据无效，请重试。") from None


@router.get("/health")
def health():
    return {"status": "ok", "mode": "live", "model_available": llm.configured(),
            "campus_transport": "REST", "amap_configured": bool(config.AMAP_WEB_KEY),
            "tavily_configured": bool(config.TAVILY_API_KEY)}


@router.post("/profile")
def profile(request: Student | Conversation) -> ProfileResult:
    if isinstance(request, Conversation):
        return execute(lambda p: p.profile(request.student, request.history, request.message))
    if not any(request.model_dump().values()):
        raise HTTPException(422, "请至少补充一项信息或使用对话入口")
    return execute(lambda p: p.profile(request))


@router.post("/directions")
def directions(profile: Profile, confirmed: bool = False) -> list[Direction]:
    if not confirmed:
        raise HTTPException(409, "请先核对并确认本次画像。")
    return execute(lambda p: p.directions(profile))


@router.post("/recommendations")
def recommendations(request: SearchRequest) -> list[Recommendation]:
    return execute(lambda p: p.recommendations(request))


@router.post("/confirm-place")
def confirm_place(request: Selection, index: int) -> Recommendation:
    if not 0 <= index < len(request.job.places) or request.job.work_mode not in {"线下", "混合"}:
        raise HTTPException(422, "请选择有效的候选办公地点。")
    return execute(lambda p: p.confirm_place(request, index))


@router.post("/preparation")
def preparation(request: Selection) -> Preparation:
    return execute(lambda p: p.preparation(request))


@router.post("/followup")
def followup(request: Followup) -> Answer:
    return execute(lambda p: p.followup(request))


@router.post("/chat")
def chat(request: Conversation) -> Reply:
    return execute(lambda p: respond(request, p))


@router.post("/attachments")
def attachment(file: UploadFile):
    return {"text": extract(file.file.read(8 * 1024 * 1024 + 1))}
