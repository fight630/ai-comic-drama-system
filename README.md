# AI 漫剧自动生成系统

基于 `Vue 3 + Vite` 和 `FastAPI + SQLite` 的 AI 漫剧自动化生成原型系统。系统围绕“故事创作 -> 脚本生成 -> 分镜拆解 -> 角色/场景/道具素材管理 -> 分镜视频任务队列 -> 结果预览与重生成”的生产流程设计，适合用于短剧、漫剧、AI 视频生成工作流的产品原型验证和本地演示。

当前版本已实现完整的前后端工作台、数据持久化、示例数据初始化、OpenAI 兼容大模型接口调用、素材/分镜/任务管理，以及可替换的图片与视频生成占位逻辑。

## 功能概览

- **仪表盘**：展示故事数量、Agent 数量、任务总数、运行中任务、最近故事和最近素材。
- **故事管理**：支持创建、编辑、查看故事，维护封面、简介、分辨率、帧率、输出目录、风格标签和故事脚本。
- **AI 脚本生成**：基于故事设定和 Agent 配置生成故事脚本；未配置大模型时使用本地 fallback 文案。
- **分镜生成与编辑**：可从脚本自动拆分分镜，也可手动新增、编辑分镜的标题、描述、时长、镜头类型、氛围标签、尺寸和帧率。
- **角色管理**：从脚本提取角色信息，维护性别、年龄、性格、外貌、服装、风格关键词和出场分镜，并生成角色占位图。
- **场景/道具管理**：从脚本提取场景和道具，支持新增、编辑、生成占位图，并关联到具体故事。
- **素材库**：集中查看角色、场景、道具素材；支持公共素材和故事内素材两种来源。
- **分镜详情工作台**：管理分镜关联的角色、场景、道具、子分镜、场景图和视频版本。
- **视频任务队列**：分镜视频生成任务进入全局串行队列，任务状态覆盖 `queued`、`running`、`completed`、`failed`。
- **视频版本管理**：同一子分镜可多次生成视频版本，保留历史结果，并支持设置当前生效版本。
- **故事问答会话**：每个故事内置右侧问答面板，可基于当前故事、脚本和 Agent 进行创作讨论，支持流式响应。
- **Agent 管理**：维护 Agent 名称、模型、系统提示词、写作风格、题材和拆分要求。
- **系统设置**：配置大模型服务地址、API Key、模型名、超时时间、ComfyUI 地址等基础参数，并支持测试大模型连接。

## 技术栈

### 前端

- `Vue 3`
- `Vite`
- `Pinia`
- `Vue Router`
- 原生 CSS 工作台界面

### 后端

- `FastAPI`
- `SQLAlchemy`
- `Pydantic`
- `SQLite`
- `uvicorn`

### 存储

- 数据库：`data/app.db`
- 媒体文件：`data/media/`
- 静态媒体访问：`http://127.0.0.1:8001/media/<filename>`

## 目录结构

```text
backend/                 FastAPI 后端服务
  app/
    routers/             REST API 路由
    main.py              应用入口、CORS、静态资源、启动初始化
    models.py            SQLAlchemy 数据模型
    schemas.py           Pydantic 数据结构
    services.py          生成、问答、任务队列等业务逻辑
    seed.py              默认配置与演示数据
frontend/                Vue 3 前端
  src/
    views/               仪表盘、故事、素材、分镜、Agent、任务、设置页面
    components/          通用组件
    stores/              Pinia 状态
    api/                 API 客户端
data/
  app.db                 SQLite 数据库
  media/                 封面、角色图、场景图、道具图、视频封面等媒体文件
docs/                    设计文档、提示词、录屏资料
start.bat                Windows 一键启动脚本
```

## 快速启动

### 方式一：Windows 一键启动

确认已安装 Python 和 Node.js 后，在项目根目录双击或执行：

```bat
start.bat
```

脚本会分别启动：

- 后端：`http://127.0.0.1:8001`
- 前端：`http://127.0.0.1:5174`

> Vite 默认端口可能根据本机占用情况自动调整，请以终端输出为准。

### 方式二：手动启动

启动后端：

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

启动前端：

```bash
cd frontend
npm install
npm run dev
```

常用地址：

- 前端工作台：`http://127.0.0.1:5173` 或终端输出的 Vite 地址
- 后端 API：`http://127.0.0.1:8001`
- 健康检查：`http://127.0.0.1:8001/api/health`
- API 文档：`http://127.0.0.1:8001/docs`

## 典型工作流

1. 在“系统设置”中配置大模型服务地址、模型名和 API Key。
2. 在“Agent 管理”中创建或调整编剧/导演 Agent。
3. 在“故事管理”中新建故事，填写简介、分辨率、帧率和输出目录。
4. 进入故事详情，生成或编辑故事脚本。
5. 基于脚本生成分镜列表。
6. 提取角色、场景和道具，补充素材设定并生成素材图。
7. 进入分镜详情，关联角色、场景、道具，生成分镜场景图。
8. 发起视频生成任务，任务进入全局串行队列。
9. 在“任务队列”查看执行状态，在分镜详情中查看视频版本并选择当前版本。

## 大模型接口说明

系统使用 OpenAI 兼容接口调用大模型：

- 模型列表测试：`GET {llm_base_url}/models`
- 对话生成：`POST {llm_base_url}/chat/completions`
- 流式问答：支持 `stream: true` 的 SSE 数据格式

关键配置项位于“系统设置”页面，也会持久化到 `system_config` 表：

- `llm_provider_name`
- `llm_base_url`
- `llm_api_key`
- `llm_model`
- `llm_timeout`
- `comfyui_base_url`

如果未配置大模型，系统仍可通过本地 fallback 内容完成演示流程；配置成功后，脚本生成、分镜拆解、角色/素材提取和问答会优先调用真实大模型。

## 当前实现边界

- 图片生成当前使用 SVG 占位图写入 `data/media/`，接口和数据结构已按真实图像生成流程预留。
- 视频生成当前通过后台串行 worker 模拟执行，生成视频封面和版本记录，不直接调用真实视频引擎。
- ComfyUI 地址和工作流配置项已预留，后续可在 `backend/app/services.py` 中替换为真实 ComfyUI API 调用。
- 音频、配音、背景音乐、音效合成暂未实现。
- 当前存储方案为本地 SQLite 和本地文件，适合单机原型；多人协作或生产环境可替换为 MySQL/PostgreSQL 与对象存储。

## 主要 API 分组

- `GET /api/health`：服务健康检查
- `/api/stories`：故事、脚本、分镜、角色、场景、道具、故事会话
- `/api/storyboards`：分镜详情、场景图、视频任务、视频版本
- `/api/assets`：全局素材库
- `/api/agents`：Agent 管理
- `/api/tasks`：任务队列
- `/api/settings`：系统配置和大模型连接测试

## 开发说明

- 后端启动时会自动创建数据表、执行轻量迁移、写入默认配置和示例数据。
- 后台任务 worker 在 FastAPI 生命周期内启动，保证任意时刻只执行一个视频任务。
- 媒体文件通过 FastAPI `StaticFiles` 从 `/media` 暴露。
- 前端 API 基础地址默认指向 `http://127.0.0.1:8001`，如需调整请查看 `frontend/src/api/client.js`。
