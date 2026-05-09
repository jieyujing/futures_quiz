# 期货刷题助手 - 后端 / Futures Exam Practice Assistant - Backend

这是刷题助手的后端部分，使用 FastAPI 构建。
This is the backend portion of the practice assistant, built with FastAPI.

## 技术栈 / Tech Stack
- **框架 (Framework)**: FastAPI
- **数据库 (Database)**: SQLAlchemy + SQLite
- **核心算法 (Core Algorithm)**: FSRS (Free Spaced Repetition Scheduler)
- **解析器 (Parsers)**: `python-docx` (Word), `PyPDF2` (PDF)
- **AI 增强 (AI Enhancement)**: OpenAI API (用于题目解析优化)

## 目录结构 / Directory Structure
- `app/`: 核心代码 (Models, Schemas, API Routes, Services)
- `data/`: SQLite 数据库存储
- `scripts/`: 数据导入脚本 (如 `import_questions.py`)

## 快速开始 / Quick Start
1. 创建虚拟环境并安装依赖 / Create virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. 启动服务 / Start the server:
   ```bash
   uvicorn app.main:app --reload --port 8005
   ```
3. 导入题目 / Import questions:
   ```bash
   python scripts/import_questions.py
   ```
