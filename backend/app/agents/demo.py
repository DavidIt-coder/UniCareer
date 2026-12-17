"""显式本地演示。五个角色使用与模型模式相同的调用约定，不联网。"""
import re
from collections.abc import Sequence

from app.agents.planner import CareerPlanner
from app.models.career import (
    Answer, Direction, Followup, Job, Preparation, Profile, ProfileResult,
    Recommendation, SearchRequest, Selection, Student, Turn,
)


class ProfileAgent:
    def run(self, student: Student, history: Sequence[Turn], message: str) -> ProfileResult:
        s = student.model_copy(deep=True)
        text = message
        # 仅识别少数明确表达。所有提取结果都能在「我的资料」中更正。
        patterns = {
            "school": r"([\u4e00-\u9fa5]{2,10}(?:大学|学院))(?!生)",
            "campus": r"([\u4e00-\u9fa5]{2,5}校区)",
            "major": r"(计算机科学与技术|计算机|软件工程|人工智能|数据科学|英语|市场营销|汉语言文学|会计|金融|设计|数学|新闻|法学)",
            "city": r"(上海|北京|广州|深圳|杭州|南京|成都|武汉|苏州|重庆|西安|天津|长沙|合肥|线上|远程)",
            "availability": r"(?:寒假|暑假|学期中|本学期|每周.{0,6}?[天日]|周末)",
            "goal": r"赚.{0,3}钱|积累.{0,4}经验|兼职|实习",
        }
        for field, pattern in patterns.items():
            matches = re.findall(pattern, text)
            if matches:
                value = "、".join(dict.fromkeys(matches))
                if field == "school":
                    value = re.sub(r"^(?:我是|我在|就读于|我就读于|学校是|来自)", "", value)
                if field == "campus":
                    value = re.split("大学|学院", value)[-1]
                setattr(s, field, value)
        skills = re.findall(r"Python|JavaScript|Java|SQL|Excel|C\+\+|数据库|数据结构|摄影|剪辑|写作|绘画|设计|编程|运营", text, re.I)
        if skills:
            s.experience = "、".join(dict.fromkeys([*filter(None, s.experience.split("、")), *skills]))[:2000]
        asked = " ".join(t.content for t in history if t.role == "assistant")
        skip = re.search("跳过|直接|推荐|看看方向|看岗位|先看|找什么", text)
        answer = ""
        if not skip and not s.experience and "感兴趣" not in asked:
            answer = "没有简历或项目也没关系。平时有什么感兴趣的事，或者一门还记得的课吗？比如整理数据、写东西、和人打交道。也可以跳过。"
        elif not skip and not s.availability and "方便工作" not in asked:
            answer = "时间会影响岗位选择。你什么时候方便工作？比如暑假、周末，或每周能去几天。"
        elif not skip and not s.city and "哪个城市" not in asked:
            answer = "希望在哪个城市找机会，还是只考虑线上？"
        summary = " · ".join(filter(None, [s.major, s.goal, s.city, s.availability]))
        profile = Profile(**s.model_dump(), summary=summary or "暂未限定求职方向")
        return ProfileResult(profile=profile, question=answer or None, ready=not answer)


class CareerAgent:
    def run(self, profile: Profile) -> list[Direction]:
        context = profile.major + profile.experience + profile.goal
        if re.search("兼职|赚钱|赚点钱", context):
            choices = [("活动协助", "现场签到与引导", "核对活动时段"), ("门店兼职", "理货和接待", "确认排班和结算"), ("线上客服", "解答常见问题", "确认设备和班次")]
            why = "如果主要考虑兼职，可以先按时间和结算方式筛选。"
        elif re.search(r"计算机|软件|Python|Java|SQL|编程|数据库|人工智能", context, re.I):
            choices = [
                ("Python 开发", "编写后端接口和自动化脚本", "练习 FastAPI 与数据库查询"),
                ("数据分析", "清洗数据，分析业务指标", "练习 SQL 和数据可视化"),
                ("软件测试", "设计测试用例，复现缺陷", "练习接口测试与 pytest"),
            ]
            why = "你提到了计算机相关背景，可以对比开发、分析和测试三种工作。"
        else:
            choices = [("内容运营", "整理选题与撰写文案", "试写一篇短稿"), ("项目助理", "跟进任务与组织活动", "练习进度管理"), ("数据整理", "维护表格和检查记录", "熟悉 Excel")]
            why = "先从对项目经验要求相对少的方向看起，看看你更喜欢文字、沟通还是表格。"
        return [Direction(name=n, work=w, gap=g, reason=why) for n, w, g in choices]


class JobSearchAgent:
    def run(self, request: SearchRequest) -> list[Job]:
        return [
            Job(id=f"demo-{i}", title=name + "实习生", company=f"虚构企业 {i}",
                city=request.profile.city or "城市待定", salary="未公开", requirement="每周出勤天数需咨询招聘方")
            for i, name in enumerate(request.directions, start=1)
        ]


class RecommendationAgent:
    def run(self, profile: Profile, jobs: list[Job]) -> list[Recommendation]:
        return [
            Recommendation(**job.model_dump(), verdict="待确认",
                           reason=f"请核实出勤安排是否符合「{profile.availability or '时间待定'}」。")
            for job in jobs
        ]

    def followup(self, request: Followup) -> Answer:
        return Answer(answer=f"示例仅回显岗位信息。{request.job.title} · {request.job.requirement}。")


class PreparationAgent:
    def run(self, request: Selection) -> Preparation:
        return Preparation(
            interview=f"针对{request.job.title}，选一个项目讲清你的职责和验证方法。",
            learning="先核实岗位所需工具，再选择一项做小型练习。",
            resume="写明个人负责的任务和实际结果，避免把团队工作写成个人贡献。",
        )



class DemoPlanner(CareerPlanner):
    def __init__(self):
        self.profile_agent = ProfileAgent()
        self.career_agent = CareerAgent()
        self.job_search_agent = JobSearchAgent()
        self.recommendation_agent = RecommendationAgent()
        self.preparation_agent = PreparationAgent()
