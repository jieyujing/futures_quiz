"""Conservative duplicate/conflict audit against legacy and new question records.

Read-only; never backfills hashes or mutates existing FSRS records.
"""
import hashlib
import json
import re
from collections import defaultdict


def canonical_text(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def content_hash(text: str) -> str:
    return hashlib.md5(canonical_text(text).encode("utf-8")).hexdigest()


def validate_question(question: dict) -> list[str]:
    errors = []
    content = canonical_text(question.get("content", ""))
    options = question.get("options") or {}
    answer = (question.get("correct_answer") or "").strip().upper()
    kind = question.get("question_type")
    expected = {"A", "B"} if kind == "判断" else {"A", "B", "C", "D"}
    if kind not in {"单选", "多选", "判断"}:
        errors.append("invalid_question_type")
    if not content:
        errors.append("empty_content")
    if not isinstance(options, dict) or set(options) != expected or any(not canonical_text(v) for v in options.values()):
        errors.append("invalid_options")
    if not answer or len(set(answer)) != len(answer) or not set(answer) <= expected:
        errors.append("invalid_answer")
    elif kind == "单选" and len(answer) != 1:
        errors.append("single_answer_expected")
    elif kind == "判断" and len(answer) != 1:
        errors.append("judgment_answer_expected")
    elif kind == "多选" and len(answer) < 2:
        errors.append("multiple_answers_expected")
    return errors


def _signature(question: dict) -> tuple:
    options = question.get("options") or {}
    if isinstance(options, str):
        try:
            options = json.loads(options)
        except (ValueError, TypeError):
            options = {}
    answer = (question.get("correct_answer") or "").strip().upper()
    return (
        question.get("question_type"),
        tuple(sorted(canonical_text(v) for v in options.values())),
        tuple(sorted(canonical_text(options.get(letter, "")) for letter in answer)),
    )


def audit_questions(candidates: list[dict], existing: list[dict]) -> dict:
    """Compare by content, not legacy hash: NULL hashes are common in old DBs."""
    index = defaultdict(set)
    for question in existing:
        index[canonical_text(question.get("content"))].add(_signature(question))
    new = []
    duplicates = []
    conflicts = []
    invalid = []
    for question in candidates:
        number = question.get("question_number")
        errors = validate_question(question)
        if errors:
            invalid.append({"number": number, "reasons": errors})
            continue
        key = canonical_text(question["content"])
        signature = _signature(question)
        if key in index:
            if signature in index[key]:
                duplicates.append(number)
            else:
                conflicts.append(number)
            continue
        index[key].add(signature)
        new.append(question)
    return {
        "new": new,
        "duplicates": duplicates,
        "conflicts": conflicts,
        "invalid": invalid,
        "ready_for_import": not invalid and not conflicts,
    }
