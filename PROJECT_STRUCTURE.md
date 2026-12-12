# 项目结构与实施状态

2026-12-12 核对。项目处于需求与设计阶段。下表左列是仓库中已有的路径，职责列描述预定实现。尚无源码的模块用 .gitkeep 保留目录，克隆后可直接按职责开发。

| 路径 | 核对结果 | 预定职责 |
|---|---|---|
| backend/requirements.txt、backend/app/config.py | 空文件 | Python 依赖、模型与工具配置 |
| backend/app/agents/ | 目录占位 | 五个 SimpleAgent 与 Python 编排类 CareerPlanner |
| backend/app/api/ | 目录占位 | FastAPI 路由、上传与单次咨询 |
| backend/app/models/ | 目录占位 | Pydantic 输入、输出与跨 Agent 契约 |
| backend/app/services/ | 目录占位 | MCP、地图、模型、附件解析 |
| frontend/package.json、tsconfig.json、vite.config.ts | 空文件 | 依赖、TypeScript、构建配置 |
| frontend/src/main.ts、App.vue、views/Home.vue | 空文件 | 入口、会话壳层、首页 |
| frontend/src/router/、services/api.ts、types/index.ts | 目录占位或空文件 | 路由、HTTP 请求、共享类型 |
| docs/（含参考资料） | 已有文档 | 现行分册、参考资料、课程 PDF 和 Word 快照 |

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

校招宝的搜索与详情已通过独立请求验证。项目自身的模型接入、工具联调和浏览器流程待验证。首个可运行版本完成后，在 [README](README.md) 补经验证的安装和启动命令。
