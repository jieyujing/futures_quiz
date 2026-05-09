# 项目概览 / Project Overview
**LKLC 期货从业资格考试刷题助手 (LKLC Futures Exam Practice Assistant)** 是一款专为期货从业资格考试设计的刷题应用。它利用 FSRS (Free Spaced Repetition Scheduler) 算法进行科学的复习调度，并追踪学习进度。应用具备现代化响应式界面和均衡的题型分布。
**LKLC Futures Exam Practice Assistant** is a futures industry qualification exam practice application. It leverages the FSRS (Free Spaced Repetition Scheduler) algorithm for scientifically optimized review scheduling and tracks learning progress.

## 核心技术与架构 / Main Technologies & Architecture
- **前端 (Frontend)**: React 19, Vite, TypeScript, TailwindCSS, Lucide Icons.
- **后端 (Backend)**: Python 3.12+, FastAPI, SQLAlchemy, SQLite, `fsrs` (FSRS-python), OpenAI.
- **架构 (Architecture)**: 客户端-服务器架构，React 前端通过 API 与 FastAPI 后端通信。数据持久化存储在本地 SQLite 数据库中。
- **Architecture**: A client-server architecture where the React frontend communicates with the FastAPI backend. Data is persisted in a local SQLite database.

# 构建与运行 / Building and Running

## Docker 部署 (推荐) / Docker Deployment (Recommended)
1. **构建并启动 / Build and Start:**
   ```bash
   docker-compose up -d --build
   ```
2. **初始化数据 (导入题目) / Initialize Data (Import questions):**
   ```bash
   docker exec -it lklc-backend python scripts/import_questions.py
   ```
3. **访问 / Access:**
   - 前端 (Frontend): `http://localhost`
   - API 文档 (API Docs): `http://localhost:8005/docs`

## 本地手动安装 / Manual Installation (Local)
1. **后端 (Backend):**
   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8005
   ```
2. **前端 (Frontend):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
3. **一键启动脚本 / One-click Start Script:**
   ```bash
   ./start.sh
   ```

# 开发规范 / Development Conventions
- **前端命令 / Frontend Commands:** `npm run dev` 启动开发服务器，`npm run build` 构建生产版本，`npm run lint` 进行代码检查。
- **后端入口 / Backend Entry Point:** FastAPI 应用实例位于 `backend/app/main.py`。
- **数据库 / Database:** 使用 SQLite，数据存储在 `backend/data/`（通过 Docker 卷持久化）。
- **代码风格 / Code Style:** 前端严格使用 TypeScript 和 ESLint。后端遵循 Python 类型提示规范，使用 Pydantic 模型。
- **数据初始化 / Data Initialization:** 使用后端 `scripts/import_questions.py` 从 `doc/` 目录解析并导入题目。
