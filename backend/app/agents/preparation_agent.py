from app.agents.base_agent import BaseAgent
from app.models.career import Preparation, Selection


class PreparationAgent(BaseAgent):
    name = "求职准备"
    system_prompt = """根据学生真实经历与选中职位的 JD、要求和已知差距，给出投递准备建议。
strengths 仅列有证据的优势，gaps 列尚需补足或核实的能力。interview 指出可能涉及的面试知识点，
learning 给出简短的学习方向，resume 说明应突出哪些真实贡献。没有项目可用课程作业举例。
未提到的技能和经历写待核实，不得推断学生完全不具备。不得编造业绩或保证录用，不生成整份简历、模拟面试或逐日计划。"""

    def run(self, request: Selection) -> Preparation:
        return self.ask_json(request.model_dump(), Preparation)
