"""无网络、无模型的示例角色。逐个替换为 SimpleAgent 时保留方法的输入输出。"""
from app.models.career import (
    Answer, Direction, Followup, Job, Preparation, Profile,
    Recommendation, SearchRequest, Selection, Student,
)


class ProfileAgent:
    def run(self, student: Student) -> Profile:
        # TODO 画像：从课程和经历提取能力证据，针对缺项追问。
        return Profile(**student.model_dump(), summary=" · ".join(filter(None, [student.major, student.goal])) or "探索求职方向")


class CareerAgent:
    def run(self, profile: Profile) -> list[Direction]:
        # TODO 方向：根据确认后的画像生成 3～5 个方向。
        return [
            Direction(name="Python 开发", work="编写后端接口和自动化脚本", gap="练习 FastAPI 与数据库查询"),
            Direction(name="数据分析", work="清洗数据，分析业务指标", gap="练习 SQL 和数据可视化"),
            Direction(name="软件测试", work="设计测试用例，复现缺陷", gap="练习接口测试与 pytest"),
        ]


class JobSearchAgent:
    def run(self, request: SearchRequest) -> list[Job]:
        # TODO 检索：用 services/campus.py 查询真实岗位，去重并保留来源。
        return [
            Job(id=f"demo-{i}", title=name + "实习生", company=f"虚构企业 {i}",
                city=request.profile.city or "城市待定", salary="未公开", requirement="每周出勤天数需咨询招聘方")
            for i, name in enumerate(request.directions, start=1)
        ]


class RecommendationAgent:
    def run(self, profile: Profile, jobs: list[Job]) -> list[Recommendation]:
        # TODO 推荐：核对硬条件，按需补查信息和通勤，输出四档结论。
        return [
            Recommendation(**job.model_dump(), verdict="待确认",
                           reason=f"请核实出勤安排是否符合「{profile.availability or '时间待定'}」。")
            for job in jobs
        ]

    def followup(self, request: Followup) -> Answer:
        # TODO 追问：根据问题和当前岗位的证据回答。
        return Answer(answer=f"示例仅回显岗位信息。{request.job.title} · {request.job.requirement}。")


class PreparationAgent:
    def run(self, request: Selection) -> Preparation:
        # TODO 准备：结合个人贡献与 JD 生成面试和学习建议。
        return Preparation(
            interview=f"针对{request.job.title}，选一个项目讲清你的职责和验证方法。",
            learning="先核实岗位所需工具，再选择一项做小型练习。",
            resume="写明个人负责的任务和实际结果，避免把团队工作写成个人贡献。",
        )
