from app.agents.demo import (
    CareerAgent, JobSearchAgent, PreparationAgent, ProfileAgent, RecommendationAgent,
)
from app.models.career import (
    Answer, Direction, Followup, Preparation, Profile, Recommendation,
    SearchRequest, Selection, Student,
)


class CareerPlanner:
    """每次请求只执行当前阶段，用户确认后的数据由前端传回。"""

    def profile(self, student: Student) -> Profile:
        return ProfileAgent().run(student)

    def directions(self, profile: Profile) -> list[Direction]:
        return CareerAgent().run(profile)

    def recommendations(self, request: SearchRequest) -> list[Recommendation]:
        jobs = JobSearchAgent().run(request)
        return RecommendationAgent().run(request.profile, jobs)

    def preparation(self, request: Selection) -> Preparation:
        return PreparationAgent().run(request)

    def followup(self, request: Followup) -> Answer:
        return RecommendationAgent().followup(request)
