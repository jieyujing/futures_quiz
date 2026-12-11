"""Read-only pilot for the text-based PDF parser (does not access SQLite or LLM).

Usage:
  cd backend && python scripts/pilot_text_pdf.py '../doc/已导入/期货基础第1套.pdf'
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.pdf_page_reader import extract_numbered_pdf
from app.services.rule_pdf_parser import parse_text
from app.services.question_quality import audit_questions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--db", type=Path, help="Existing SQLite for read-only duplicate audit")
    args = parser.parse_args()
    pages = extract_numbered_pdf(str(args.pdf))
    result = parse_text(pages)
    numbers = [q["question_number"] for q in result.questions]
    existing = []
    if args.db:
        db = sqlite3.connect(f"file:{args.db.resolve()}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        try:
            existing = [dict(row) for row in db.execute(
                "SELECT question_type, content, options, correct_answer, content_hash FROM questions"
            )]
        finally:
            db.close()
    audit = audit_questions(result.questions, existing)
    ready = result.complete and audit["ready_for_import"]
    print(json.dumps({
        "file": args.pdf.name,
        "headings": result.headings,
        "validated_questions": len(result.questions),
        "unresolved": result.unresolved,
        "existing_questions_checked": len(existing),
        "new_questions": len(audit["new"]),
        "duplicates": len(audit["duplicates"]),
        "conflicts": audit["conflicts"],
        "invalid": audit["invalid"],
        "ready_for_import": ready
    }, ensure_ascii=False, indent=2))
    if not ready:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
