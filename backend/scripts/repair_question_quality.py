"""Conservative one-time repairs of historic question-quality anomalies.

Only reclassifies answer-count type mismatches when the stored explanation
independently states the exact same answer. Other problems are quarantined
in a separate table, without modifying FSRS records or answer history.
"""
import argparse
import json
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def anomaly(row: dict) -> list[str]:
    ans = (row["correct_answer"] or "").strip().upper()
    errors = []
    try:
        opts = json.loads(row["options"]) if isinstance(row["options"], str) else row["options"]
    except (ValueError, TypeError):
        opts = None
    if not ans:
        errors.append("missing_answer")
    if not isinstance(opts, dict) or not opts:
        errors.append("missing_options")
    elif any(not isinstance(value, str) or not value.strip() for value in opts.values()):
        errors.append("empty_option")
    if row["question_type"] == "单选" and len(ans) > 1:
        errors.append("single_multiple_answers")
    if row["question_type"] == "多选" and len(ans) == 1:
        errors.append("multiple_single_answer")
    if isinstance(opts, dict) and ans and not set(ans).issubset(set(opts)):
        errors.append("answer_outside_options")
    return errors


def explanation_confirms_answer(answer: str, explanation: str) -> bool:
    text = (explanation or "").replace("，", "").replace("、", "").replace(",", "").replace(" ", "").upper()
    evidence = re.findall(r"(?:本题(?:选择?|选)|正确答案(?:是|为)?)([A-D]{1,4})", text)
    return bool(answer) and any("".join(sorted(x)) == "".join(sorted(answer)) for x in evidence)


def plan(rows: list[dict]) -> dict:
    updates, exclusions = [], []
    for row in rows:
        errors = anomaly(row)
        if not errors:
            continue
        answer = (row["correct_answer"] or "").strip().upper()
        only_type = errors == ["single_multiple_answers"] or errors == ["multiple_single_answer"]
        if only_type and explanation_confirms_answer(answer, row["explanation"]):
            new_type = "多选" if len(answer) > 1 else "单选"
            updates.append((row["id"], row["question_type"], new_type))
        else:
            exclusions.append((row["id"], ";".join(errors)))
    return {"updated_types": updates, "exclusions": exclusions}


def execute(db: sqlite3.Connection, *, apply: bool = False) -> dict:
    db.row_factory = sqlite3.Row
    rows = [dict(x) for x in db.execute(
        "SELECT id,question_type,correct_answer,options,explanation FROM questions"
    )]
    repair = plan(rows)
    before = len(rows)
    if apply:
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("""
                CREATE TABLE IF NOT EXISTS question_quality_exclusions(
                    question_id INTEGER PRIMARY KEY REFERENCES questions(id),
                    reason VARCHAR(200) NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            for id, old, new in repair["updated_types"]:
                cur = db.execute(
                    "UPDATE questions SET question_type=? WHERE id=? AND question_type=?",
                    (new, id, old),
                )
                if cur.rowcount != 1:
                    raise RuntimeError(f"stale question {id}")
            for id, reason in repair["exclusions"]:
                db.execute(
                    "INSERT OR IGNORE INTO question_quality_exclusions(question_id,reason) VALUES (?,?)",
                    (id, reason),
                )
            if db.execute("SELECT COUNT(*) FROM questions").fetchone()[0] != before:
                raise RuntimeError("row count drift")
            if db.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("FK errors")
            db.commit()
        except BaseException:
            db.rollback()
            raise
    return {
        "total": before,
        "type_corrections": len(repair["updated_types"]),
        "type_correction_ids": [x[0] for x in repair["updated_types"]],
        "quarantined": len(repair["exclusions"]),
        "quarantine_ids": [x[0] for x in repair["exclusions"]],
        "quarantine_reasons": dict(Counter(r for _, reason in repair["exclusions"] for r in reason.split(";"))),
        "applied": apply,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--expected-total", type=int, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not args.db.is_file():
        raise SystemExit("database missing")
    db = sqlite3.connect(str(args.db), timeout=30, isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    try:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SystemExit("database integrity failed")
        if db.execute("SELECT COUNT(*) FROM questions").fetchone()[0] != args.expected_total:
            raise SystemExit("unexpected question count")
        backup = None
        if args.apply:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = args.db.with_name(args.db.name + ".before-quality-" + stamp)
            if backup.exists():
                raise SystemExit("backup name collision")
            destination = sqlite3.connect(str(backup))
            try:
                db.backup(destination)
                if destination.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise RuntimeError("backup verification failed")
            finally:
                destination.close()
        outcome = execute(db, apply=args.apply)
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("post-check failed")
        if args.apply:
            remaining = plan([dict(x) for x in db.execute(
                "SELECT id,question_type,correct_answer,options,explanation FROM questions"
            )])
            excluded = {x[0] for x in db.execute("SELECT question_id FROM question_quality_exclusions")}
            if remaining["updated_types"] or any(i not in excluded for i, _ in remaining["exclusions"]):
                raise RuntimeError("unresolved active anomaly")
            outcome["remaining_anomalies"] = len(remaining["exclusions"])
            outcome["exclusion_rows"] = len(excluded)
        outcome["backup"] = str(backup) if backup else None
        print(json.dumps(outcome, ensure_ascii=False))
    finally:
        db.close()


if __name__ == "__main__":
    main()
