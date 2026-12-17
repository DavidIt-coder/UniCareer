import re
from collections.abc import Callable
from typing import Literal

import httpx

from pydantic import BaseModel, Field

from app.agents.base_agent import BaseAgent
from app.models.career import (
    Answer, Commute, Evidence, Followup, Job, Place, Profile, Recommendation, Selection, Text,
)
from app.services.amap import AmapService
from app.services.tavily import TavilyService


class Claim(BaseModel):
    field: Literal["salary", "address", "attendance"]
    value: Text
    index: int = Field(ge=0, le=4)


class Verification(BaseModel):
    claims: list[Claim] = Field(max_length=3)


OPTIONAL_ERRORS = (httpx.HTTPError, OSError, RuntimeError, ValueError, KeyError, TypeError, IndexError)


class Assessment(BaseModel):
    """仅接收匹配分析，岗位事实和最终档位由程序提供。"""

    reason: Text
    matches_goal: bool
    strengths: list[Text] = Field(default_factory=list)
    gaps: list[Text] = Field(default_factory=list)
    tradeoffs: list[Text] = Field(default_factory=list)
    conflicts: list[Text] = Field(default_factory=list)
    hard_unknowns: list[Text] = Field(default_factory=list)
    unknowns: list[Text] = Field(default_factory=list)


def missing(value: str | None) -> bool:
    return not value or value.strip() in {"未公开", "未知", "待确认", "面议", "未说明"}


def needed_fields(profile: Profile, job: Job) -> list[str]:
    needs = " ".join([*profile.hard_conditions, *profile.soft_preferences,
                      profile.goal, profile.availability, profile.preference])
    fields = []
    if missing(job.salary) and re.search("薪|工资|元|赚钱|收入", needs):
        fields.append("salary")
    if (missing(job.attendance) and not days(job.jd or "") and not days(job.requirement)
            and re.search("周|出勤|到岗|天|时间", needs)):
        fields.append("attendance")
    if (job.work_mode != "线上" and missing(job.address)
            and (profile.commute_origin or profile.campus or "通勤" in needs)):
        fields.append("address")
    return fields


def days(text: str) -> int | None:
    # 岗位给出 3～5 天时，先取最低要求；仅比较明确的每周天数。
    text = text.translate(str.maketrans("一二三四五六七", "1234567"))
    match = re.search(r"(?:每周|一周|1周|周)[^\d，。]{0,9}([1-7])(?:\s*[-~～至到]\s*[1-7])?\s*天", text)
    return int(match[1]) if match else None


def check_limits(profile: Profile, job: Job, commute: Commute | None) -> tuple[list[str], list[str]]:
    conflicts, unknowns = [], []
    for rule in profile.hard_conditions:
        available = days(rule)
        if available is not None:
            required = days(job.attendance or "") or days(job.requirement) or days(job.jd or "")
            if required is None:
                unknowns.append("每周出勤要求未公开")
            elif required > available and not re.search("至少|不少于", rule):
                conflicts.append(f"每周要求 {required} 天，最多可到岗 {available} 天")

        if re.search("薪|工资|收入|元/天|元/小时", rule):
            floor = re.search(r"(\d+(?:\.\d+)?)", rule)
            unit = "天" if re.search(r"日薪|每天|/天|/日", rule) else (
                "小时" if re.search(r"时薪|每小时|/小时", rule) else None
            )
            if missing(job.salary):
                unknowns.append("薪资未公开")
            elif unit and floor:
                salary = job.salary.replace("/日", "/天")
                salary = re.sub(r"^(日薪|时薪)\s*(\d+)\s*元?$",
                                lambda m: m[2] + ("/天" if m[1] == "日薪" else "/小时"), salary)
                pay = re.fullmatch(r"\s*(\d+)(?:\s*[-~～至]\s*(\d+))?\s*元?\s*/\s*(天|小时)\s*", salary)
                if not pay or pay[3] != unit:
                    unknowns.append("需核实薪资数额与计价单位")
                elif float(pay[2] or pay[1]) < float(floor[1]):
                    conflicts.append(f"薪资 {job.salary} 低于要求「{rule}」")
                elif float(pay[1]) < float(floor[1]):
                    unknowns.append("薪资区间跨越最低要求")

        if "通勤" in rule and job.work_mode != "线上":
            limit = re.search(r"(\d+(?:\.\d+)?)\s*(分钟|小时)", rule.replace("一小时", "1小时"))
            if not commute or commute.duration_minutes is None or commute.address_status != "明确":
                unknowns.append("实际通勤耗时待确认")
            elif limit and commute.duration_minutes > float(limit[1]) * (60 if limit[2] == "小时" else 1):
                conflicts.append(f"通勤约 {commute.duration_minutes:g} 分钟，超过「{rule}」")
    return conflicts, unknowns


class RecommendationAgent(BaseAgent):
    name = "综合推荐"
    system_prompt = """结合画像与岗位证据，逐项核实硬条件、技能、出勤、薪资、通勤和首要目标。
分析任务只给匹配依据，不修改岗位，不在 reason 中决定推荐档位。matches_goal 表示符合首要目标。
conflicts 只列有明确证据的硬性冲突，hard_unknowns 只列无法核实的硬性条件。
画像未提及某技能或经历不能推断为不会或没有。JD 必备项没有对应画像证据时只列入 hard_unknowns，禁止列为 conflicts。避免重复已知冲突与待核实项，每项简述。
软偏好取舍写 tradeoffs，其他缺失写 unknowns。strengths 和 gaps 必须有画像或 JD 支撑。
薪资不能跨单位推算，预估地址不能证明实际通勤。线上无需通勤。
核验任务只从给定网页片段摘录同一企业、职位、招聘批次和城市的明确事实。严禁使用注册地址、
其他职位或其他年份数据。index 为从 0 开始的来源序号，value 必须逐字出现在该片段中。无证据返回空 claims。
追问任务只根据当前岗位与已有证据回答，缺少信息就说明，不编造新事实。"""

    def __init__(
        self,
        supplement: Callable[[Job, list[str]], dict] | None = None,
        route: Callable[[str, str], Commute] | None = None,
        *,
        tavily: TavilyService | None = None,
        amap: AmapService | None = None,
    ):
        super().__init__()
        if tavily:
            self.tools["search_web"] = tavily.search
        if amap:
            self.tools.update(geocode=amap.geocode, search_poi=amap.search_poi,
                              plan_transit=amap.plan_transit)
        self.supplement = supplement
        self.route = route

    @staticmethod
    def build_recommendation_query(
        profile: Profile, job: Job, commute: Commute | None, evidence: dict,
        conflicts: list[str], unknowns: list[str],
    ) -> dict:
        return {
            "task": "分析匹配", "profile": profile.model_dump(), "job": job.model_dump(),
            "commute": commute.model_dump() if commute else None,
            "补查字段": evidence, "已知冲突": conflicts, "待核实硬条件": unknowns,
        }

    def _verify(self, job: Job, fields: list[str], city: str) -> list[Evidence]:
        labels = {"address": "办公地址", "salary": "薪资", "attendance": "每周出勤"}
        year = job.grad_year or (job.publish_date or "")[:4]
        if not job.batch or not city or not year.isdigit() or re.search("[、，,；;]", job.title):
            return []
        query = " ".join([job.company, city, job.title[:90], job.batch, year,
                          *(labels[k] for k in fields)])
        hits = self.call_tool("search_web", query=query)
        required = [job.company, job.title, city, job.batch, year]
        hits = [h for h in hits if all(not token or token in h.title + " " + h.content[:1800]
                                      for token in required)]
        if not hits:
            return []
        sources = [{"index": i, "title": h.title, "content": h.content[:1800]}
                   for i, h in enumerate(hits)]
        result = self.ask_json({"task": "核验", "fields": fields, "city": city,
                                "job": job.model_dump(), "sources": sources}, Verification)
        verified = {}
        for claim in result.claims:
            if claim.index >= len(hits) or claim.field not in fields:
                continue
            hit = hits[claim.index]
            content = sources[claim.index]["content"]
            if claim.value not in content or (claim.field == "address" and "注册地址" in content):
                continue
            verified[claim.field] = Evidence(field=claim.field, value=claim.value,
                                             title=hit.title, url=hit.url)
        return list(verified.values())

    def _commute(self, profile: Profile, job: Job, city: str, places: list[Place],
                 notes: list[str], chosen: Place | None = None) -> Commute | None:
        origin = profile.commute_origin or " ".join(filter(None, [profile.school, profile.campus]))
        if not origin or job.work_mode not in {"线下", "混合"}:
            return None
        if self.route and not missing(job.address):
            return self.route(origin, job.address)
        if "geocode" not in self.tools:
            return None
        if chosen is not None:
            destination = chosen
            status = "明确"
        elif not missing(job.address):
            destination = self.call_tool("geocode", address=job.address, city=city)
            status = "明确"
        elif city:
            candidates = self.call_tool("search_poi", keywords=job.company, city=city)
            places.extend(p for p in candidates if job.company in p.name)
            if len(places) > 1:
                notes.append("存在多个候选办公地点，请先确认地址")
                return None
            destination = places[0] if places else None
            status = "预估"
        else:
            destination = None
            status = "待确认"
        if not destination:
            notes.append("办公地点待确认")
            return None
        start = self.call_tool("geocode", address=origin, city=city)
        if not start:
            notes.append("通勤起点待确认")
            return None
        route = self.call_tool("plan_transit", origin=start.location, destination=destination.location,
                               origin_citycode=start.citycode, destination_citycode=destination.citycode)
        return route.model_copy(update={"origin": origin, "destination": destination.address,
                                        "address_status": status})

    def confirm_place(self, selection: Selection, index: int) -> Recommendation:
        selected = selection.job
        if not 0 <= index < len(selected.places) or selected.work_mode not in {"线下", "混合"}:
            raise ValueError("请选择有效的候选办公地点")
        chosen = selected.places[index]
        row = Job.model_validate(selected.model_dump())
        row.address = chosen.address + " " + chosen.name
        return self._evaluate(selection.profile, row, chosen, selected.evidence)

    def _evaluate(self, profile: Profile, job: Job, chosen: Place | None = None,
                  existing: list[Evidence] | None = None) -> Recommendation:
        notes: list[str] = []
        evidence: list[Evidence] = existing or []
        places: list[Place] = []
        city = profile.city or job.city
        if city in {"线上", "远程", "不限", "全国"} or re.search("[,，、]", city):
            city = ""
        fields = needed_fields(profile, job)
        updates = {}
        if not chosen and fields and (self.supplement or "search_web" in self.tools):
            try:
                if self.supplement:
                    extra = self.supplement(job, fields)
                else:
                    evidence = self._verify(job, fields, city)
                    extra = {e.field: e.value for e in evidence}
                updates = {k: extra[k] for k in fields
                           if isinstance(extra.get(k), str) and not missing(extra[k])}
                job = Job.model_validate({**job.model_dump(), **updates})
            except OPTIONAL_ERRORS as exc:
                notes.append("Tavily 未配置" if str(exc) == "Tavily 未配置" else "补查失败，保留原岗位资料")
        for field, label in {"salary": "薪资", "attendance": "出勤要求", "address": "办公地址"}.items():
            if field in fields and missing(getattr(job, field)):
                notes.append(label + "未核实")
        try:
            commute = self._commute(profile, job, city, places, notes, chosen)
        except OPTIONAL_ERRORS as exc:
            commute = None
            notes.append("高德地图未配置" if str(exc) == "高德地图未配置" else "路线查询失败，通勤待确认")
        conflicts, unknowns = check_limits(profile, job, commute)
        query = self.build_recommendation_query(profile, job, commute, updates, conflicts, unknowns)
        query["证据来源"] = [e.model_dump() for e in evidence]
        try:
            analysis = self.ask_json(query, Assessment)
        except OPTIONAL_ERRORS:
            # 保留可追溯的原岗位和规则已识别的冲突，不为缺失的模型结论打高分。
            note = "模型匹配分析未完成，请核对招聘原文或稍后重试"
            analysis = Assessment(reason=note, matches_goal=False, hard_unknowns=[note])
        conflicts = list(dict.fromkeys(conflicts + analysis.conflicts))
        hard_missing = list(dict.fromkeys(unknowns + analysis.hard_unknowns))
        if conflicts:
            verdict, reason = "暂不推荐", conflicts[0]
        elif hard_missing:
            verdict, reason = "待确认", hard_missing[0]
        elif analysis.matches_goal and not analysis.gaps and not analysis.tradeoffs:
            verdict, reason = "优先推荐", analysis.reason
        else:
            verdict, reason = "可以考虑", analysis.reason
        return Recommendation(
            **job.model_dump(), verdict=verdict, reason=reason, commute=commute,
            evidence=evidence, places=places, strengths=analysis.strengths, gaps=analysis.gaps, conflicts=conflicts,
            unknowns=list(dict.fromkeys(hard_missing + analysis.unknowns + notes)),
        )

    def run(self, profile: Profile, jobs: list[Job]) -> list[Recommendation]:
        order = ["优先推荐", "可以考虑", "待确认", "暂不推荐"]
        return sorted((self._evaluate(profile, job) for job in jobs),
                      key=lambda result: order.index(result.verdict))

    def followup(self, request: Followup) -> Answer:
        return self.ask_json({"task": "追问", **request.model_dump()}, Answer)
