"""Atomic and idempotent import of already parsed, fully validated questions."""
import json
import sqlite3

from .question_quality import audit_questions, content_hash


def _existing_rows(db: sqlite3.Connection) -> list[dict]:
    db.row_factory = sqlite3.Row
    return [dict(row) for row in db.execute(
        "SELECT question_type,content,options,correct_answer,content_hash FROM questions"
    )]


def import_verified(db: sqlite3.Connection, questions: list[dict], subject: str,
                    source: str, *, apply: bool = False, fail_after: int | None = None) -> dict:
    """Recheck under a write lock, then commit all or no new questions.

    Dry-run uses the same audit but makes no changes. The test-only failure
    injection verifies that partial batches roll back.
    """
    if not questions:
        raise ValueError("empty question set")
    if len({q.get("question_number") for q in questions}) != len(questions):
        raise ValueError("duplicate question numbers in source")
    if not subject or not source:
        raise ValueError("subject and source must not be empty")
    if apply:
        db.execute("BEGIN IMMEDIATE")
    try:
        audit = audit_questions(questions, _existing_rows(db))
        if not audit["ready_for_import"]:
            raise ValueError(f"unresolved conflicts/invalid questions: {audit['conflicts']} {audit['invalid']}")
        count = 0
        if apply:
            for question in audit["new"]:
                db.execute(
                    "INSERT INTO questions (subject,source,question_type,question_number,content,content_hash,options,correct_answer,explanation) "
                    "VALUES (?,?,?,?,?,?,?,?,?)",
                    (subject, source, question["question_type"], question["question_number"],
                     question["content"], content_hash(question["content"]),
                     json.dumps(question["options"], ensure_ascii=False),
                     question["correct_answer"], question.get("explanation", "")),
                )
                count += 1
                if fail_after is not None and count >= fail_after:
                    raise RuntimeError("injected insert failure")
            db.commit()
        return {
            "parsed": len(questions),
            "candidate_new": len(audit["new"]),
            "duplicates": len(audit["duplicates"]),
            "inserted": count,
            "applied": apply,
        }
    except BaseException:
        if apply:
            db.rollback()
        raise
