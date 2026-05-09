# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

期货刷题助手 - 基于 FSRS (Free Spaced Repetition Scheduler) 算法的期货从业考试备考应用。

## 常用命令

### 后端 (Backend)

```bash
cd backend

# 创建虚拟环境并安装依赖
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt

# 启动开发服务器
uvicorn app.main:app --reload --port 8005

# 批量导入题库（从 doc 目录）
python scripts/import_questions.py

# 批量转换题目为 FSRS 卡片
python scripts/batch_convert_flashcards.py
```

### 前端 (Frontend)

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build

# 代码检查
npm run lint
```

## 架构概述

### 技术栈

- **后端**: Python 3.12 + FastAPI + SQLAlchemy + FSRS-4 + OpenAI API
- **前端**: React 19 + TypeScript + Tailwind CSS 4 + Vite 8 + Recharts
- **数据库**: SQLite (存储于 `backend/data/quiz.db`)
- **LLM**: OpenAI 兼容 API (用于题目解析和卡片转换)

### 目录结构

```
LKLC期货押题/
├── backend/                # Python 后端
│   ├── app/
│   │   ├── api/           # API 路由 (questions, practice, import, flashcards)
│   │   ├── models/        # SQLAlchemy 数据模型
│   │   ├── schemas/       # Pydantic 请求/响应模型
│   │   ├── services/      # 业务逻辑层
│   │   │   ├── fsrs_service.py      # FSRS 调度核心
│   │   │   ├── parser_service.py    # DOCX 解析
│   │   │   ├── llm_card_service.py  # LLM 卡片转换
│   │   │   └── agent_parser.py      # Agent 题目解析
│   │   ├── core/          # 配置
│   │   └── main.py        # FastAPI 入口
│   ├── scripts/           # 执行脚本
│   └── data/              # SQLite 数据库目录
├── frontend/              # React 前端
│   ├── src/
│   │   ├── components/    # UI 组件
│   │   ├── pages/         # 页面 (Home, Practice, QuestionBank)
│   │   └── services/      # API 调用封装
│   └── package.json
├── doc/                   # 题库源文件目录 (待导入的 DOCX/PDF)
├── docs/                  # 设计文档
│   └── plans/             # 实现计划
│   └── superpowers/       # 功能规格和计划
└── .claude/               # Claude 元数据
```

### 核心数据模型

- **Question**: 题目表 - 存储 content、options、correct_answer、explanation
- **LearningRecord**: FSRS 学习记录 - difficulty、stability、retrievability、next_review
- **AnswerHistory**: 答题历史 - user_answer、is_correct、rating、time_spent
- **Flashcard**: FSRS 卡片 - 由 LLM 从题目提取的概念/规则/易错卡片

### API 端点

| 路径 | 模块 | 功能 |
|------|------|------|
| `/questions/` | questions.py | 题目 CRUD |
| `/practice/next` | practice.py | FSRS 智能推荐题目 |
| `/practice/mistakes` | practice.py | 错题专项练习 |
| `/practice/answer` | practice.py | 提交答案 |
| `/practice/rate` | practice.py | FSRS 评分 (1-4) |
| `/practice/dashboard` | practice.py | 馴页统计 |
| `/import/docx` | import_api.py | 导入 DOCX 题库 |

## FSRS 算法核心

### 参数说明

- **Stability (S)**: 记忆稳定性，表示遗忘概率降到 90% 需要的天数
- **Difficulty (D)**: 题目难度，范围 0-1
- **Retrievability (R)**: 当前记忆可提取概率，R < 0.7 表示需要复习

### 出题策略

`fsrs_service.py` 中 `get_next_questions()` 的策略：
1. 优先获取已到期题目 (R < 0.9, next_review <= now)
2. 按题型比例平衡分配 (单选 45%、多选 35%、判断 20%)
3. 不足时从新题目补充
4. 结果随机打乱顺序

### 掌握程度判定

- 熟练掌握: stability >= 15天 且 retrievability >= 0.7
- 基本掌握: stability >= 5天 且 retrievability >= 0.7
- 正在学习: stability < 5天 且 retrievability >= 0.7
- 需要复习: retrievability < 0.7

## 题库导入流程

1. 将 DOCX/PDF 文件放入 `doc/` 目录
2. 运行 `python scripts/import_questions.py`
3. 脚本自动：
   - 提取元数据（来源、科目、套号）
   - 调用 Agent 解析题目
   - 基于内容哈希去重
   - 入库并归档文件到 `doc/已导入/`

## LLM 配置

后端通过 `app/core/config.py` 配置 OpenAI 兼容 API：

```python
OPENAI_BASE_URL = "http://192.168.100.99:8317/v1"
OPENAI_API_KEY = "sk-jieyujing"
OPENAI_MODEL = "deepseek-v3"
```

可通过环境变量覆盖。

## 前端路由

| 路由 | 页面 | 说明 |
|------|------|------|
| `/` | Home | Dashboard 统计首页 |
| `/practice` | Practice | 刷题界面 |
| `/bank` | QuestionBank | 题库管理 |

## 关键约定

### 后端

- 数据库使用 SQLite，路径 `backend/data/quiz.db`
- 所有 API 响应使用 Pydantic schemas
- FSRS 评分：Again(1) / Hard(2) / Good(3) / Easy(4)
- 题目内容使用 MD5 哈希去重

### 前端

- 使用 HashRouter (`HashRouter`)
- API baseURL 自动检测: `http://${window.location.hostname}:8005`
- 默认科目可通过 localStorage 持久化: `f_practice_default_subject`

## Change Log (Changelog)

- 2026-04-21: 初始化项目文档