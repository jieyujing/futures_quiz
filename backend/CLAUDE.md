[Root Directory](../CLAUDE.md) > **backend**

# Backend Module - 期货刷题助手后端

## 模块职责

提供基于 FSRS 算法的期货从业考试刷题应用的后端 API 服务，包括题库管理、智能出题调度、学习记录追踪、LLM 题目解析等功能。

## 入口和启动

- **入口文件**: `app/main.py`
- **启动命令**: `uvicorn app.main:app --reload --port 8005`
- **数据库**: SQLite，存储于 `data/quiz.db`

## 外部接口 (API)

| 路由前缀 | 模块 | 功能 |
|---------|------|------|
| `/questions/` | `api/questions.py` | 题目 CRUD，统计 |
| `/practice/` | `api/practice.py` | FSRS 智能出题、答题评分、Dashboard |
| `/import/` | `api/import_api.py` | DOCX/PDF 题库导入 |
| `/flashcards/` | `api/flashcards.py` | FSRS 卡片管理 |

## 核心依赖

```
requirements.txt:
- fastapi >= 0.109.0
- uvicorn[standard] >= 0.27.0
- sqlalchemy >= 2.0.25
- fsrs >= 4.0.0
- openai >= 1.0.0
- python-docx >= 1.1.0
- PyPDF2 >= 3.0.1
```

## 数据模型

| 模型 | 文件 | 说明 |
|------|------|------|
| Question | `models/question.py` | 题目表 |
| LearningRecord | `models/learning_record.py` | FSRS 学习记录 |
| AnswerHistory | `models/learning_record.py` | 答题历史 |
| Flashcard | `models/flashcard.py` | LLM 生成的卡片 |

## 服务层

| 服务 | 文件 | 功能 |
|------|------|------|
| FSRSService | `services/fsrs_service.py` | FSRS 调度核心：出题策略、评分更新、统计 |
| QuestionParser | `services/parser_service.py` | DOCX 解析 |
| LLMCardService | `services/llm_card_service.py` | LLM 卡片生成 |
| AgentParser | `services/agent_parser.py` | Agent 题目解析 |
| FileReader | `services/file_reader.py` | 文件读取 (DOCX/PDF) |

## LLM 配置

`core/config.py`:
- OPENAI_BASE_URL: 默认 `http://192.168.100.99:8317/v1`
- OPENAI_API_KEY: 默认 `sk-jieyujing`
- OPENAI_MODEL: 默认 `deepseek-v3`

## 执行脚本

| 脚本 | 功能 |
|------|------|
| `scripts/import_questions.py` | 批量导入题库 |
| `scripts/batch_convert_flashcards.py` | 批量转换题目为卡片 |

## 关键文件列表

- `app/main.py` - FastAPI 入口
- `app/database.py` - SQLAlchemy 配置
- `app/core/config.py` - 应用配置
- `app/services/fsrs_service.py` - FSRS 核心算法
- `app/api/practice.py` - 刷题 API
- `app/models/question.py` - 题目模型
- `app/models/learning_record.py` - 学习记录模型
- `scripts/import_questions.py` - 题库导入脚本

## Change Log

- 2026-04-21: 初始化模块文档