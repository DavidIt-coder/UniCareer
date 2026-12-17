# 项目结构与实施状态

2026-12-13 更新。Mission 6 已接入分步求职分析、推荐和岗位咨询，启动与检查命令见 [README](README.md)。

| 位置 | 已实现 | 待接入 |
|---|---|---|
| backend/app/agents/ | [五个 BaseAgent 子类与 CareerPlanner](docs/设计/智能体工作流.md)，demo.py 仅用于测试 | 跨专业回归 |
| backend/app/api/、models/ | FastAPI 八个 POST 接口、健康检查与证据模型 | 课程验收 |
| backend/app/services/ | 模型、PDF / OCR 与[三个外部服务](docs/设计/外部工具接入.md) | 更多专业的真实样例 |
| backend/tests/ | 数据模型、角色、协作、HTTP 与工具测试 | 课程演示回归 |
| frontend/src/views/、components/ | 分组问答、基础资料、附件选择、画像核对、方向、岗位证据、高德公交跳转、求职准备 | 更多地址样本 |
| frontend/src/composables/、services/、types/ | [五步求职流程](docs/设计/接口与数据.md)、HTTP 客户端与接口类型 | 真实数据扩展 |
| frontend/src/router/ | 保留空目录，当前单页无需路由 | 暂无 |

## 目标模块边界

```mermaid
flowchart LR
  UI["Vue 3 分步求职页面"] -->|HTTP| API["FastAPI"]
  API --> Flow["CareerPlanner 固定编排"]
  Flow --> Agents["五个专业智能体"]
  Agents --> Model["ECNU-Plus 或 DeepSeek"]
  Agents --> Tools["校招宝 / 高德 / Tavily"]
  UI --> Context["浏览器内的本次咨询上下文"]
  API -->|阶段结果| UI
```

前端采用 Vue 3、TypeScript、Vite 和 Ant Design Vue。FastAPI 使用 Pydantic 验证输入和阶段结果。CareerPlanner 在学生确认画像、选择方向和选中岗位后继续推进流程。模型服务接入 ECNU-Plus 或 DeepSeek，工具服务按需调用外部接口。

## 建议实施顺序

| 阶段 | 工作 | 完成依据 |
|---|---|---|
| 1 | 环境及工具接入 | 模型与校招宝能返回有效结果，Tavily 和高德分别验证成功与失败分支 |
| 2 | 用户画像、职业探索 | 无简历也能完成补问、确认画像并选方向 |
| 3 | 岗位搜索 | 由选择生成检索词，取详情、去重、保留原始链接 |
| 4 | 综合推荐 | 能解释硬性冲突、信息不足与推荐排序，按需跳转高德公交 |
| 5 | 求职准备 | 选中岗位后生成有经历依据的面试重点和学习方向 |
| 6 | 前端联调 | 一次咨询从资料填写运行到建议，展示真实进度与基本错误提示 |
| 7 | 课程验收 | 按 [用例与演示](docs/验收/用例与演示.md) 记录真实运行，提交实验报告和视频 |

当前验证范围见[验收记录](docs/验收/用例与演示.md)。已验证从模型检索计划到真实招聘结果的接口调用。
