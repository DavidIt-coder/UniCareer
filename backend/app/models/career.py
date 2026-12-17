from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Skill(BaseModel):
    """技能水平与支撑判断的经历。"""

    name: str
    level: Literal["学过", "使用过", "待确认"] = "待确认"
    evidence: str = ""


class Student(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", str_max_length=4000)

    # 基本信息
    school: str = ""
    campus: str = ""
    major: str = ""
    grade: str = ""
    education: str = ""

    # 能力与经历
    courses: list[str] = Field(default_factory=list)
    skills: list[Skill] = Field(default_factory=list)
    experience: str = ""

    # 求职信息与限制
    city: str = ""
    availability: str = ""
    goal: str = ""
    preference: str = ""
    commute_origin: str = ""
    hard_conditions: list[str] = Field(default_factory=list)
    soft_preferences: list[str] = Field(default_factory=list)


class Profile(Student):
    summary: str


class ProfileResult(BaseModel):
    """画像草稿。ready 仅表示可以进入核对，不代表学生已确认。"""

    profile: Profile
    question: str | None = None
    ready: bool = False


class Direction(BaseModel):
    name: Text
    work: Text
    gap: Text
    reason: str = ""
    keywords: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    profile: Profile
    directions: list[Text] = Field(min_length=1, max_length=5)
    keywords: dict[Text, list[Text]] = Field(default_factory=dict, max_length=5)


class Job(BaseModel):
    id: Text
    title: Text
    company: Text
    city: str = ""
    salary: Text
    requirement: Text
    source_url: str | None = None
    batch: str | None = None
    grad_year: str | None = None
    publish_date: str | None = None
    jd: str | None = None
    address: str | None = None
    attendance: str | None = None
    deadline: str | None = None
    queried_at: str | None = None
    work_mode: Literal["线下", "线上", "混合", "未知"] = "未知"


class Location(BaseModel):
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(ge=-90, le=90)


class Place(BaseModel):
    name: str
    address: str
    location: Location
    citycode: str = Field(pattern=r"^\d{3,4}$")


class Evidence(BaseModel):
    field: Literal["salary", "attendance", "address"]
    value: Text
    title: str
    url: str


class Commute(BaseModel):
    """未知距离或耗时保留为 None，避免误判为零通勤。"""

    origin: str = ""
    destination: str = ""
    origin_location: Location | None = None
    destination_location: Location | None = None
    distance_km: float | None = Field(default=None, ge=0)
    duration_minutes: float | None = Field(default=None, ge=0)
    transport: str = "公共交通"
    address_status: Literal["明确", "预估", "待确认"] = "待确认"


class Recommendation(Job):
    verdict: Literal["优先推荐", "可以考虑", "待确认", "暂不推荐"]
    reason: Text
    commute: Commute | None = None
    places: list[Place] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)


class Selection(BaseModel):
    profile: Profile
    job: Recommendation


class Preparation(BaseModel):
    interview: Text
    learning: Text
    resume: Text
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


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
    use_model: Literal[True] = True


class Reply(BaseModel):
    result: ProfileResult
    student: Student
    answer: str = Field(min_length=1)
    directions: list[Direction] = Field(default_factory=list, max_length=5)
