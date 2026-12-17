from collections.abc import Sequence

from app.agents.career_agent import CareerAgent
from app.agents.job_search_agent import JobSearchAgent
from app.agents.preparation_agent import PreparationAgent
from app.agents.profile_agent import ProfileAgent
from app.agents.recommendation_agent import RecommendationAgent
from app.services.amap import AmapService
from app.services.campus import CampusService
from app.services.tavily import TavilyService
from app.models.career import (
    Answer, Direction, Followup, Preparation, Profile, ProfileResult, Recommendation,
    SearchRequest, Selection, Student, Turn,
)


class CareerPlanner:
    """按阶段协调无状态角色。调用方保留会话，并在用户确认后提交下一阶段。"""

    def __init__(self):
        self.profile_agent = ProfileAgent()
        self.career_agent = CareerAgent()
        self.job_search_agent = JobSearchAgent(CampusService())
        self.recommendation_agent = RecommendationAgent(tavily=TavilyService(), amap=AmapService())
        self.preparation_agent = PreparationAgent()

    def profile(
        self, student: Student, history: Sequence[Turn] = (), message: str = "",
    ) -> ProfileResult:
        return self.profile_agent.run(student, history, message)

    def directions(self, profile: Profile) -> list[Direction]:
        return self.career_agent.run(profile)

    def recommendations(self, request: SearchRequest) -> list[Recommendation]:
        jobs = self.job_search_agent.run(request)
        if not jobs:
            return []
        return self.recommendation_agent.run(request.profile, jobs)

    def confirm_place(self, selection: Selection, index: int) -> Recommendation:
        return self.recommendation_agent.confirm_place(selection, index)

    def preparation(self, request: Selection) -> Preparation:
        return self.preparation_agent.run(request)

    def followup(self, request: Followup) -> Answer:
        return self.recommendation_agent.followup(request)
