"""Safe transactional import, explicitly opt-in via --apply.

A SQLite backup of the live database is created before any write.
Usage:
 python scripts/import_verified_pdf.py /path/to/text.pdf --db /path/to/quiz.db --subject 基础知识 --source PDF_期货基础第1套
 python scripts/import_verified_pdf.py ... --apply --expected-before 3832
"""
import argparse
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.pdf_page_reader import extract_numbered_pdf
from app.services.rule_pdf_parser import parse_text
from app.services.transactional_import import import_verified


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--expected-before", type=int)
    args = parser.parse_args()
    report = parse_text(extract_numbered_pdf(str(args.pdf)))
    if not report.complete:
        raise SystemExit(f"unsafe source: headings={report.headings}, unresolved={report.unresolved}")
    if not args.db.is_file():
        raise SystemExit("database does not exist")
    db = sqlite3.connect(str(args.db), timeout=30, isolation_level=None)
    db.execute("PRAGMA busy_timeout=30000")
    try:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SystemExit("database integrity check failed")
        before = db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        if args.expected_before is not None and before != args.expected_before:
            raise SystemExit(f"database count changed: expected {args.expected_before}, got {before}")
        backup_path = None
        if args.apply:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup_path = args.db.with_name(args.db.name + f".before-p1-{stamp}")
            if backup_path.exists():
                raise SystemExit("backup already exists")
            backup = sqlite3.connect(str(backup_path))
            try:
                db.backup(backup)
                if backup.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise SystemExit("backup integrity check failed")
            finally:
                backup.close()
        outcome = import_verified(db, report.questions, args.subject, args.source, apply=args.apply)
        after = db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        if after != before + outcome["inserted"]:
            raise RuntimeError("post-commit count mismatch")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("foreign key violations")
        print(json.dumps({"pdf": args.pdf.name, "before": before, "after": after,
                          "backup": str(backup_path) if backup_path else None, **outcome}, ensure_ascii=False))
    finally:
        db.close()


if __name__ == "__main__":
    main()
