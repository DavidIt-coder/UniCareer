"""把聊天请求和画像结果转换为页面消息，不额外调用模型。"""
from app.agents.planner import CareerPlanner
from app.models.career import Conversation, Reply, Student


def respond(req: Conversation, planner: CareerPlanner) -> Reply:
    result = planner.profile(req.student, req.history, req.message)
    profile = result.profile
    student = Student.model_validate(profile.model_dump(exclude={"summary"}))
    answer = result.question or f"{profile.summary}\n请核对画像，可以继续补充或确认后探索方向。"
    return Reply(student=student, answer=answer, result=result)
