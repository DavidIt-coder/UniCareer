"""模型只规划检索词。Mission 5 由校招宝适配器提供候选与详情。"""
import re
from datetime import date, datetime, timezone
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.agents.base_agent import BaseAgent
from app.models.career import Job, SearchRequest, Text
from app.services.campus import CampusService, CampusUnavailable


class InvalidSearchPlan(ValueError):
    pass


class SearchPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: Literal["search_campus_jobs"] = "search_campus_jobs"
    keywords: list[Text] = Field(min_length=1, max_length=5)
    work_type: Literal["实习", "兼职", "不限"] = "不限"


class JobSearchAgent(BaseAgent):
    name = "岗位搜索"
    system_prompt = """为用户选定的方向各生成一个简短、具体的招聘检索词，按原顺序排列。
如果用户说找相关的、都可以等笼统意向，结合专业、技能和目标选择一个具体职位核心词，不要照抄口语。
仅根据明确的目标判断实习或兼职，否则不限。不要添加城市、学历、个人资料或条件到关键词。
禁止生成招聘记录、公司、薪资、网址或工具结果。"""

    def __init__(self, campus: CampusService | None = None):
        super().__init__()
        self.campus = campus
        if campus is not None:
            self.tools = {"search_campus_jobs": campus.search_campus_jobs,
                          "get_job_detail": campus.get_job_detail}

    def build_plan(self, request: SearchRequest) -> SearchPlan:
        supplied = {name: request.keywords[name][0] for name in request.directions
                    if request.keywords.get(name)}
        if supplied:
            missing = [name for name in request.directions if name not in supplied]
            if missing:
                extra = self.build_plan(request.model_copy(update={"directions": missing, "keywords": {}}))
                supplied.update(zip(missing, extra.keywords))
                work_type = extra.work_type
            else:
                goal = request.profile.goal
                types = [kind for kind in ("实习", "兼职") if kind in goal]
                work_type = types[0] if len(types) == 1 else "不限"
            return SearchPlan(keywords=[supplied[name] for name in request.directions], work_type=work_type)

        plan = self.ask_json({
            "directions": request.directions,
            "major": request.profile.major,
            "skills": [s.name for s in request.profile.skills],
            "goal": request.profile.goal,
            "preference": request.profile.preference,
        }, SearchPlan)
        if len(plan.keywords) != len(request.directions):
            raise ValueError("每个方向需要一个检索词")
        return plan

    def run(self, request: SearchRequest) -> list[Job]:
        if self.campus is None:
            raise CampusUnavailable("校招宝服务不可用，请先接入招聘服务")
        try:
            plan = self.build_plan(request)
        except ValidationError:
            raise
        except (ValueError, KeyError, TypeError, httpx.HTTPStatusError) as exc:
            raise InvalidSearchPlan("检索词生成失败") from exc
        # 校招宝已通过 batch 过滤实习，重复拼进职位名会漏掉「软件测试工程师」等标题。
        if plan.work_type == "实习":
            plan.keywords = [re.sub(r"实习生?$", "", word).strip() or word for word in plan.keywords]
        candidates = {}
        city = request.profile.city.removesuffix("市")
        attempted = set()
        failure = None
        for name, keyword in zip(request.directions, plan.keywords):
            # 首词无结果时至多尝试一个备选，保留原城市、学历与批次。
            for term in [keyword, *request.keywords.get(name, [])[1:2]]:
                if term in attempted:
                    continue
                attempted.add(term)
                try:
                    rows = self.call_tool(plan.tool, q=term, city=city, education=request.profile.education,
                                          work_type=plan.work_type, limit=20)
                except (CampusUnavailable, httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                    failure = exc
                    break
                found = False
                for row in rows[:20]:
                    job_id = str(row.get("id") or "").strip()
                    if city and city not in {"不限", "全国", "线上", "远程"} and row.get("city"):
                        if city not in row["city"] and not re.search("全国|不限|远程|线上", row["city"]):
                            continue
                    if job_id and row.get("title", "").strip():
                        candidates.setdefault(job_id, row)
                        found = True
                if found:
                    break
            if isinstance(failure, CampusUnavailable):
                break

        jobs = []
        ranked = sorted(candidates.items(), key=lambda pair: not any(
            word.casefold() in pair[1]["title"].casefold() for word in plan.keywords))
        for job_id, row in ranked[:8]:
            try:
                detail = self.call_tool("get_job_detail", job_id=job_id)
                if not detail or str(detail.get("id", job_id)) != job_id:
                    raise ValueError("校招宝详情为空或岗位 ID 不一致")
                data = {**row, **{k: v for k, v in detail.items() if v not in (None, "")}}
                data["id"] = job_id
                if not data.get("source_url"):
                    raise ValueError("校招宝岗位缺少原始链接")
                data["salary"] = data.get("salary") or "未公开"
                data["requirement"] = data.get("requirement") or "未公开"
                data["queried_at"] = data.get("queried_at") or datetime.now(timezone.utc).isoformat()
                job = Job.model_validate(data)
                if job.deadline and re.fullmatch(r"\d{4}-\d{2}-\d{2}", job.deadline) and job.deadline < date.today().isoformat():
                    continue
                jobs.append(job)
            except (CampusUnavailable, httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                failure = exc
                if isinstance(exc, CampusUnavailable):
                    break
        if not jobs and failure:
            if isinstance(failure, httpx.TimeoutException):
                raise failure
            raise CampusUnavailable("校招宝未能返回可核实的岗位") from failure
        return jobs
