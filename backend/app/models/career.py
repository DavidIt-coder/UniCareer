from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Student(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", str_max_length=4000)

    school: str = ""
    campus: str = ""
    major: str = ""
    city: str = ""
    experience: str = ""
    availability: str = ""
    goal: str = ""
    preference: str = ""


class Profile(Student):
    summary: str


class Direction(BaseModel):
    name: Text
    work: Text
    gap: Text


class SearchRequest(BaseModel):
    profile: Profile
    directions: list[Text] = Field(min_length=1, max_length=5)


class Job(BaseModel):
    id: Text
    title: Text
    company: Text
    city: str = ""
    salary: Text
    requirement: Text


class Recommendation(Job):
    verdict: Literal["优先推荐", "可以考虑", "待确认", "暂不推荐"]
    reason: Text


class Selection(BaseModel):
    profile: Profile
    job: Recommendation


class Preparation(BaseModel):
    interview: Text
    learning: Text
    resume: Text


class Followup(Selection):
    question: Text


class Answer(BaseModel):
    answer: Text



class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)


class Conversation(BaseModel):
    student: Student
    history: list[Turn] = Field(default_factory=list, max_length=16)
    message: str = Field(min_length=1, max_length=12000, pattern=r"\S")
    use_model: bool = False


class Reply(BaseModel):
    student: Student
    answer: str = Field(min_length=1)
    directions: list[Direction] = Field(default_factory=list, max_length=5)
