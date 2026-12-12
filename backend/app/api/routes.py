from fastapi import APIRouter, UploadFile, HTTPException

from app.agents.dialogue import respond
from app.models.career import Conversation, Reply
from app.services import llm
from app.services.attachments import extract

from app.agents.planner import CareerPlanner
from app.models.career import (
    Answer, Direction, Followup, Preparation, Profile, Recommendation,
    SearchRequest, Selection, Student,
)

router = APIRouter(prefix="/api")
planner = CareerPlanner()


@router.get("/health")
def health():
    return {"status": "ok", "mode": "demo", "model_available": llm.configured()}


@router.post("/profile")
def profile(student: Student) -> Profile:
    if not any(student.model_dump().values()):
        raise HTTPException(422, "请至少补充一项信息或使用对话入口")
    return planner.profile(student)


@router.post("/directions")
def directions(profile: Profile) -> list[Direction]:
    return planner.directions(profile)


@router.post("/recommendations")
def recommendations(request: SearchRequest) -> list[Recommendation]:
    return planner.recommendations(request)


@router.post("/preparation")
def preparation(request: Selection) -> Preparation:
    return planner.preparation(request)


@router.post("/followup")
def followup(request: Followup) -> Answer:
    return planner.followup(request)



@router.post("/chat")
def chat(request: Conversation) -> Reply:
    return respond(request)


@router.post("/attachments")
def attachment(file: UploadFile):
    return {"text": extract(file.file.read(8 * 1024 * 1024 + 1))}
