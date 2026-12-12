# 项目结构与实施状态

2026-12-12 核对。项目处于需求与设计阶段。下表左列是仓库中已有的路径，职责列描述预定实现。尚无源码的模块用 .gitkeep 保留目录，克隆后可直接按职责开发。

| 路径 | 核对结果 | 预定职责 |
|---|---|---|
| backend/requirements.txt、backend/app/config.py | 空文件 | Python 依赖、模型与工具配置 |
| backend/app/agents/ | 目录占位 | 六个专业 Agent、追问总控、首次编排 |
| backend/app/api/ | 目录占位 | FastAPI 路由、上传、会话、任务事件 |
| backend/app/models/ | 目录占位 | Pydantic 输入、输出与跨 Agent 契约 |
| backend/app/services/ | 目录占位 | MCP、地图、模型、附件解析、存储边界 |
| frontend/package.json、tsconfig.json、vite.config.ts | 空文件 | 依赖、TypeScript、构建配置 |
| frontend/src/main.ts、App.vue、views/Home.vue | 空文件 | 入口、会话壳层、首页 |
| frontend/src/router/、services/api.ts、types/index.ts | 目录占位或空文件 | 路由、HTTP 与 SSE、共享类型 |
| docs/（含参考资料） | 已有文档 | 现行分册、参考资料、课程 PDF 和 Word 快照 |

## 目标模块边界

```mermaid
flowchart LR
  UI["Vue 3 对话与卡片"] -->|HTTP| API["FastAPI"]
  API --> Flow["首次编排与追问路由"]
  Flow --> Agents["HelloAgents 专业智能体"]
  Agents --> Model["ECNU-Plus 或 DeepSeek"]
  Agents --> Tools["校招宝 / 高德 / Tavily"]
  Flow --> DB[("SQLite")]
  Flow -->|进度事件| API
  API -->|SSE| UI
```

模型服务负责调用与结构化解析，工具服务负责协议、超时与字段归一化。决定是否允许重新搜索、写入结果或修改条件的逻辑由后端编排层负责。前端根据任务状态呈现卡片和交互。

## 建议实施顺序

| 阶段 | 需要打通的路径 | 完成依据 |
|---|---|---|
| 1　最小闭环 | 文字输入 → 画像确认 → 选方向 → 校招宝搜索与详情 → 岗位卡片 | 能从页面打开对应原始公告，缺项如实展示 |
| 2　输入与记忆 | 简历、课表、补问、SQLite 与新会话 | 跨学期用例通过，旧课表不会覆盖本次时间 |
| 3　推荐与工具 | 高德、Tavily、匹配、协商 | 能解释一次匹配及一次未匹配，补查有来源 |
| 4　交互与验收 | 进度、收藏、对比、追问、求职准备 | 完整录制主用例，核对异常场景和课程材料 |

校招宝搜索与详情已通过独立请求验证。项目自身的服务启动、HelloAgents 工具适配和浏览器联调均待验证。首个可运行版本完成后，在 [README](README.md) 补经验证的安装和启动命令。
