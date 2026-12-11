from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Form
from sqlalchemy import func
from sqlalchemy.orm import Session
from typing import Optional, Dict
import os
import tempfile
from ..database import get_db
from ..models import Question
from ..services.parser_service import QuestionParser
from ..services.file_reader import FileReader
from ..services.pdf_parser_strategy import PDFParserRegistry, CustomTemplateStrategy

router = APIRouter(prefix="/import", tags=["题库导入"])
parser = QuestionParser()


import hashlib

def get_content_hash(content: str) -> str:
    """计算题目内容的MD5哈希"""
    return hashlib.md5(content.encode("utf-8")).hexdigest()

@router.post("/docx")
async def import_docx(
    file: UploadFile = File(...),
    subject: str = "基础知识",
    db: Session = Depends(get_db)
):
    """导入单个docx文件"""
    if not file.filename.endswith(".docx"):
        raise HTTPException(status_code=400, detail="只支持docx文件")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        questions = parser.parse_docx(tmp_path)
        source = file.filename.replace(".docx", "")
        added_count = 0

        # 获取现有题目的哈希，用于去重
        existing_hashes = {h[0] for h in db.query(Question.content_hash).all()}

        for q in questions:
            if not q.get("content") or not q.get("options"):
                continue

            content_hash = get_content_hash(q["content"])
            if content_hash in existing_hashes:
                continue

            db_question = Question(
                subject=subject,
                source=source,
                question_type="单选",
                question_number=q.get("question_number"),
                content=q["content"],
                content_hash=content_hash,
                options=q["options"],
                correct_answer=q.get("correct_answer", ""),
                explanation=q.get("explanation", "")
            )
            db.add(db_question)
            existing_hashes.add(content_hash)
            added_count += 1

        db.commit()

        return {
            "message": "导入成功",
            "filename": file.filename,
            "total_parsed": len(questions),
            "added": added_count
        }
    finally:
        os.unlink(tmp_path)


@router.get("/sources")
def list_sources(db: Session = Depends(get_db)):
    """列出所有已导入的题库来源"""
    counts = db.query(Question.source, func.count(Question.id)).group_by(Question.source).all()
    return [{"source": source, "count": count} for source, count in counts]


@router.delete("/source/{source_name}")
def delete_by_source(source_name: str, db: Session = Depends(get_db)):
    """删除指定来源的所有题目"""
    count = db.query(Question).filter(Question.source == source_name).delete()
    db.commit()
    return {"message": f"已删除 {count} 道题目"}


@router.get("/strategies")
def list_strategies():
    """列出可用的 PDF 解析策略"""
    return {
        "strategies": PDFParserRegistry.available(),
        "default": "llm",
        "description": {
            "llm": "LLM 智能解析（推荐，能处理各种格式）",
            "custom": "用户自定义正则模板"
        }
    }


@router.post("/pdf")
async def import_pdf(
    file: UploadFile = File(...),
    subject: str = Form(default="基础知识"),
    source: Optional[str] = Form(default=None),
    strategy: str = Form(default="llm"),
    custom_template: Optional[str] = Form(default=None),
    db: Session = Depends(get_db)
):
    """
    导入 PDF 题库

    Args:
        file: PDF 文件
        subject: 科目
        source: 来源名称（可选，默认使用文件名）
        strategy: 解析策略（llm 或 custom）
        custom_template: 自定义模板 JSON（仅 strategy=custom 时需要）
            格式: {
                "question_pattern": "正则表达式",
                "option_pattern": "正则表达式",
                "answer_pattern": "正则表达式",
                "explanation_pattern": "正则表达式（可选）",
                "question_type": "单选|多选|判断"
            }
    """
    if not file.filename or not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="只支持 PDF 文件")

    # 选择解析策略
    if strategy == "custom":
        if not custom_template:
            raise HTTPException(status_code=400, detail="custom 策略需要提供 custom_template")
        try:
            template_dict = eval(custom_template) if isinstance(custom_template, str) else custom_template
            pdf_parser = PDFParserRegistry.create_custom(template_dict)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"模板解析失败: {e}")
    else:
        pdf_parser = PDFParserRegistry.get(strategy)
        if not pdf_parser:
            raise HTTPException(status_code=400, detail=f"未知策略: {strategy}")

    # 保存临时文件
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # 读取 PDF 文本
        try:
            text = FileReader.read_pdf(tmp_path)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"PDF 读取失败: {e}")

        if not text or not text.strip():
            raise HTTPException(status_code=400, detail="PDF 文本提取失败，文件可能是扫描版图片")

        print(f"PDF 提取文本长度: {len(text)} 字符")

        # 使用策略解析
        try:
            questions = pdf_parser.parse(text)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"题目解析失败: {e}")

        print(f"解析出 {len(questions)} 道题目")

        if not questions:
            return {
                "message": "未解析出题目",
                "filename": file.filename,
                "total_parsed": 0,
                "added": 0
            }

        # 入库
        source_name = source or file.filename.replace(".pdf", "")
        existing_hashes = {h[0] for h in db.query(Question.content_hash).all()}
        added_count = 0
        skipped_count = 0

        for q in questions:
            content = q.get("content", "").strip()
            if not content:
                continue

            content_hash = get_content_hash(content)
            if content_hash in existing_hashes:
                skipped_count += 1
                continue

            db_question = Question(
                subject=subject,
                source=source_name,
                question_type=q.get("question_type", "单选"),
                question_number=q.get("question_number"),
                content=content,
                content_hash=content_hash,
                options=q.get("options", {}),
                correct_answer=q.get("correct_answer", ""),
                explanation=q.get("explanation", "")
            )
            db.add(db_question)
            existing_hashes.add(content_hash)
            added_count += 1

        db.commit()

        return {
            "message": "导入成功",
            "filename": file.filename,
            "strategy": strategy,
            "total_parsed": len(questions),
            "added": added_count,
            "skipped": skipped_count
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入异常: {type(e).__name__}: {e}")
    finally:
        os.unlink(tmp_path)