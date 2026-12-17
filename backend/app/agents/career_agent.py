from pydantic import BaseModel, Field, field_validator

from app.agents.base_agent import BaseAgent
from app.models.career import Direction, Profile, Text


class SuggestedDirection(Direction):
    reason: Text
    keywords: list[Text] = Field(min_length=1)


class CareerOptions(BaseModel):
    directions: list[SuggestedDirection] = Field(min_length=3, max_length=5)

    @field_validator("directions")
    @classmethod
    def distinct_names(cls, items: list[SuggestedDirection]) -> list[SuggestedDirection]:
        if len({item.name.casefold() for item in items}) != len(items):
            raise ValueError("职业方向不能重复")
        return items


class CareerAgent(BaseAgent):
    name = "职业探索"
    system_prompt = """结合学生专业、课程、技能证据、可用时段和首要目标，提供 3～5 个不同方向。
简述日常工作、推荐依据、能力差距和适合检索的短关键词。推荐依据中简述发展路径。首个关键词只写职位核心词，不加城市、学历、实习批次。不要承诺出勤等未核实条件。允许跨专业和低门槛兼职。
信息有限时说明不确定性，不虚构具体企业、招聘岗位、薪资或经历。"""

    def run(self, profile: Profile) -> list[Direction]:
        result = self.ask_json({"profile": profile.model_dump()}, CareerOptions)
        return list(result.directions)
