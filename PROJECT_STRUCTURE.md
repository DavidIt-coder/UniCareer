# 项目结构与实施状态

2026-12-12 更新。当前可独立运行本地演示，启动与检查命令见 [README](README.md)。

| 位置 | 已实现 | 待接入 |
|---|---|---|
| backend/app/agents/ | dialogue.py 对话引导，planner.py 固定编排，demo.py 提供五个角色的示例实现和 TODO | HelloAgents SimpleAgent 与真实提示词 |
| backend/app/api/、models/ | FastAPI 五个 POST 接口、健康检查与 Pydantic 模型 | 真实工具结果 |
| backend/app/services/ | 可选模型对话、本地 PDF / OCR 与 MCP 工具发现入口 | 实际检索、地图、Tavily |
| backend/tests/ | 示例流程和无效请求测试 | 真实服务联调 |
| frontend/src/views/、components/ | 多轮对话、选填资料、文件预览、方向和示例岗位 | 地图、真实推荐证据 |
| frontend/src/composables/、services/、types/ | 本次会话、HTTP 客户端与接口类型 | 真实数据扩展 |
| frontend/src/router/ | 保留空目录，当前单页无需路由 | 暂无 |

## 目标模块边界

```mermaid
flowchart LR
  UI["Vue 3 对话与卡片"] -->|HTTP| API["FastAPI"]
  API --> Flow["CareerPlanner 固定编排"]
  Flow --> Agents["HelloAgents 专业智能体"]
  Agents --> Model["ECNU-Plus 或 DeepSeek"]
  Agents --> Tools["校招宝 / 高德 / Tavily"]
  Flow --> Context["本次咨询上下文"]
  API -->|阶段结果| UI
```

前端采用 Vue 3、TypeScript、Vite 和 Ant Design Vue。FastAPI 使用 Pydantic 验证输入和阶段结果。CareerPlanner 在学生确认画像、选择方向和选中岗位后继续推进流程。模型服务接入 ECNU-Plus 或 DeepSeek，工具服务按需调用外部接口。

## 建议实施顺序

| 阶段 | 工作 | 完成依据 |
|---|---|---|
| 1 | 环境及工具接入 | 模型与校招宝能返回有效结果，Tavily 和高德分别验证成功与失败分支 |
| 2 | 用户画像、职业探索 | 无简历也能完成补问、确认画像并选方向 |
| 3 | 岗位搜索 | 由选择生成检索词，取详情、去重、保留原始链接 |
| 4 | 综合推荐 | 能解释硬性冲突、信息不足与推荐排序，按需展示通勤地图 |
| 5 | 求职准备 | 选中岗位后生成有经历依据的面试重点和学习方向 |
| 6 | 前端联调 | 一次咨询从表单运行到建议，展示真实进度与基本错误提示 |
| 7 | 课程验收 | 按 [用例与演示](docs/验收/用例与演示.md) 记录真实运行，提交实验报告和视频 |

本地演示已在浏览器验证。校招宝此前曾独立查询成功，本次通过项目 MCP 客户端初始化返回 HTTP 403，尚未确认原因。模型调用需配置密钥后另行验证。
