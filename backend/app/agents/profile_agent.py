import re
from collections.abc import Sequence

from pydantic import BaseModel, Field, field_validator

from app.agents.base_agent import BaseAgent
from app.models.career import Profile, ProfileResult, Student, Text, Turn


class ProfileUpdate(BaseModel):
    student: Student
    summary: Text
    question: str = Field(default="", max_length=300)

    @field_validator("question")
    @classmethod
    def single_question(cls, value: str) -> str:
        # 保留第一个问题，避免多个追问导致整份画像无法使用。
        return re.split(r"(?<=[？?])", value.strip(), maxsplit=1)[0]


class ProfileAgent(BaseAgent):
    name = "用户画像"
    system_prompt = """根据当前资料、历史和本轮消息（可含简历、课表文字）提取画像。
student 只写新增或更正的字段，未提到的省略，不用空值覆盖。列表更新时合并旧条目并去重。
仅以学生陈述为依据，以最新更正为准。只上过课记为学过，有实际使用证据才记为使用过，
不确定则待确认。记录简短依据，不复制联系方式。区分本学期、寒暑假、每周空闲日和例外。
必须满足的条件写入 hard_conditions，尽量满足的写入 soft_preferences。summary 只概括现状。
question 最多问一个影响选择、尚未回答的问题。没有项目可从课程作业或兴趣引导。
信息足够、用户要直接推荐或跳过时返回空字符串，不重复询问。"""

    def run(self, student: Student, history: Sequence[Turn] = (), message: str = "") -> ProfileResult:
        update = self.ask_json(
            {"student": student.model_dump(), "message": message}, ProfileUpdate, history
        )
        fields = student.model_dump()
        fields.update(update.student.model_dump(exclude_unset=True))
        profile = Profile(**fields, summary=update.summary)
        question = update.question
        if message.strip() in {"跳过", "先跳过", "跳过这个问题，先推荐方向"}:
            question = ""
        if any(t.role == "assistant" and question in t.content for t in history):
            question = ""
        return ProfileResult(profile=profile, question=question or None, ready=not question)
