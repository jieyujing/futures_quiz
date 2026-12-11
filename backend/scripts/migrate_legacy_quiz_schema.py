"""One-column compatibility migration for historical quiz.db restore.

Adds learning_records.is_ignored only if absent, transactionally.
Always backs up the source database before --apply.
"""
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def migrate(db: sqlite3.Connection, apply: bool = False) -> dict:
    columns = {r[1] for r in db.execute("PRAGMA table_info(learning_records)")}
    if not columns:
        raise ValueError("learning_records table missing")
    if "is_ignored" in columns:
        return {"changed": False, "already_present": True}
    if not apply:
        return {"changed": False, "already_present": False}
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("ALTER TABLE learning_records ADD COLUMN is_ignored BOOLEAN NOT NULL DEFAULT 0")
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return {"changed": True, "already_present": False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--expected-questions", required=True, type=int)
    args = parser.parse_args()
    if not args.db.is_file():
        raise SystemExit("SQLite database missing")
    db = sqlite3.connect(str(args.db), timeout=30, isolation_level=None)
    try:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SystemExit("SQLite integrity check failed")
        before = {
            table: db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
            for table in ("questions", "learning_records", "answer_history")
        }
        if before["questions"] != args.expected_questions:
            raise SystemExit("unexpected question count")
        backup_path = None
        if args.apply:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup_path = args.db.with_name(args.db.name + ".before-schema-" + stamp)
            if backup_path.exists():
                raise SystemExit("backup name collision")
            backup = sqlite3.connect(str(backup_path))
            try:
                db.backup(backup)
                if backup.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise SystemExit("invalid backup")
            finally:
                backup.close()
        outcome = migrate(db, apply=args.apply)
        after = {
            table: db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
            for table in before
        }
        if before != after:
            raise RuntimeError("row counts changed")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("foreign key violations")
        print(json.dumps({"before": before, "after": after, "backup": str(backup_path) if backup_path else None, **outcome}))
    finally:
        db.close()


if __name__ == "__main__":
    main()
