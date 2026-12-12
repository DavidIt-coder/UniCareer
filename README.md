# 大学生智能求职助手

**职引 · UniCareer** 帮助大学生从课程、项目经历与可用时间出发，探索职业方向，查找真实实习和兼职岗位，比较出勤、通勤和能力要求，并获得面试与学习建议。

**当前阶段**　直接对话或导入简历、历史课程照片和课表。默认本地规则引导，模型对话需先配置再手动启用。方向可多选或自填，岗位均为虚构示例。真实检索、地图和补查尚未接入。

在「我的资料」核对并保存学校、校区、专业和课程经历，可跨咨询复用。资料使用当前浏览器的本地存储，未加密，共用电脑请及时清除。聊天、岗位、临时条件和原附件不持久化。课表摘要需填写有效期，按需手动带入。

## 本地启动

在仓库根目录打开两个 PowerShell 终端。本次验证使用 Python 3.14 和 Node.js 24。首次运行需创建虚拟环境并安装依赖。

**终端一 · 后端**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 18001
```

**终端二 · 前端**

```powershell
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --strictPort
```

再次启动时，各自在对应目录执行最后一行即可。打开 [本地页面](http://127.0.0.1:18081/) 直接输入求职问题，或在 [FastAPI 接口页](http://127.0.0.1:18001/docs) 查看请求和响应结构。

后端测试在 backend 下执行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`。前端在 frontend 下执行 `npm run build`。

可选的独立检测在 backend 下运行。演示无需密钥，检测会访问外部服务。

- `.\.venv\Scripts\python.exe -m app.services.campus` 尝试列出校招宝 MCP 工具。当前环境初始化返回 HTTP 403。
- `.\.venv\Scripts\python.exe -m app.services.llm` 发送一条测试消息。先复制 `.env.example` 为 `.env` 并填写三个 LLM 配置项。基础地址不含 `/chat/completions`。重启后端并刷新页面，勾选「使用模型」后会向配置的服务发送资料、当前消息和近期对话。

## 项目目录

```text
UniCareer/
├── README.md                         # 项目介绍与文档导航
├── AGENTS.md                         # AI 开发协作约定
├── PROJECT_STRUCTURE.md              # 架构、模块职责与实施进度
├── DESIGN.md                         # 页面与交互设计
├── backend/                          # Python 后端骨架
│   ├── app/
│   │   ├── agents/                   # 示例角色与 CareerPlanner
│   │   ├── api/                      # FastAPI 路由
│   │   ├── models/                   # Pydantic 数据模型
│   │   ├── services/                 # 模型、PDF、OCR 与 MCP 检测
│   │   ├── config.py                 # 运行配置
│   │   └── main.py                   # FastAPI 入口
│   ├── tests/                        # 接口测试
│   ├── .env.example                  # 配置模板
│   └── requirements.txt              # 后端依赖
├── frontend/                         # Vue 3 前端骨架
│   ├── src/
│   │   ├── components/               # 资料编辑与方向选择
│   │   ├── composables/              # 单次咨询状态
│   │   ├── router/                   # 预留路由目录
│   │   ├── services/api.ts           # 后端请求
│   │   ├── types/index.ts            # TypeScript 类型
│   │   ├── views/Home.vue            # 首页与求职咨询
│   │   ├── landscape.svg
│   │   ├── style.css
│   │   ├── App.vue                   # 根组件
│   │   └── main.ts                   # 前端入口
│   ├── public/icon.svg
│   ├── index.html
│   ├── package-lock.json
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
└── docs/
    ├── 产品/
    │   └── 需求规格.md
    ├── 设计/
    │   ├── 智能体工作流.md
    │   ├── 接口与数据.md
    │   └── 检索与匹配.md
    ├── 验收/
    │   └── 用例与演示.md
    └── 参考/
        ├── 智能旅行助手.md
        ├── 大模型原理课程大作业要求.pdf
        └── 大学生智能求职助手-需求与系统设计.docx
```

## 课程版目标工作流

Python 编排类 `CareerPlanner` 按固定顺序调用五个智能体。学生先确认画像、选择方向，再从真实岗位中选出想深入了解的职位。系统在本次咨询中保留上下文，按需补查资料和估算通勤。

**用户画像 → 职业探索 → 岗位搜索 → 综合推荐 → 求职准备**

## 从哪里开始

| 想了解什么 | 阅读入口 |
|---|---|
| 产品面向谁，具体要做哪些功能 | [产品需求 F01–F08](docs/产品/需求规格.md) |
| 仓库有哪些文件、实现从哪里开始 | [项目结构与实施状态](PROJECT_STRUCTURE.md) |
| 表单、确认卡、对话、地图和进度怎么展示 | [交互设计](DESIGN.md) |
| 五个智能体怎样协作，追问如何处理 | [主流程与工具调用时序图](docs/设计/智能体工作流.md) |
| 校招宝、高德、Tavily 如何配合，缺资料怎么办 | [检索与匹配规则](docs/设计/检索与匹配.md) |
| 接口与单次会话如何衔接 | [接口与数据设计草案](docs/设计/接口与数据.md) |
| 如何验证功能、录制 Demo 和准备报告 | [验收用例与演示](docs/验收/用例与演示.md) |
| 开发助手修改项目时需要遵循什么 | [仓库协作约定](AGENTS.md) |

## 课程与参考资料

- [课程大作业要求（密钥已脱敏）](docs/参考/大模型原理课程大作业要求.pdf) 规定提交内容。项目采用自选场景路线。
- [需求与系统设计 Word 版](docs/参考/大学生智能求职助手-需求与系统设计.docx) 汇总课程版需求、工作流图和验收用例，便于离线阅读。
- [HelloAgents 第 13 章](https://github.com/datawhalechina/hello-agents/tree/main/docs/chapter13) 提供多智能体协作参考。[智能旅行助手参考说明](docs/参考/智能旅行助手.md) 保留原项目说明、启动示例与署名。
