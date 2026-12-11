"""End-to-end FSRS sampling contract and SQL random-sort guardrail."""
import random
import unittest
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Question, LearningRecord, QuestionQualityExclusion
from app.services.fsrs_service import FSRSService


class FSRSSamplingTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                                    poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        questions = []
        for i in range(1, 451):
            kind = ("单选", "多选", "判断")[(i - 1) % 3]
            questions.append(Question(
                id=i, subject="基础知识" if i % 2 else "法律法规",
                source="rare" if i <= 5 else "normal",
                question_type=kind, content=f"Question {i}",
                options={"A": "a", "B": "b"}, correct_answer="A",
            ))
        self.db.add_all(questions)
        self.db.add_all([
            LearningRecord(question_id=6, next_review=datetime.now()-timedelta(days=2),
                           retrievability=.1, mistake_count=1, review_count=1, is_ignored=False),
            LearningRecord(question_id=9, next_review=datetime.now()-timedelta(days=1),
                           retrievability=.5, mistake_count=1, review_count=1, is_ignored=False),
            LearningRecord(question_id=12, next_review=datetime.now()+timedelta(days=20),
                           retrievability=.9, mistake_count=0, review_count=1, is_ignored=True),
            QuestionQualityExclusion(question_id=1, reason="bad"),
            QuestionQualityExclusion(question_id=2, reason="bad"),
            QuestionQualityExclusion(question_id=3, reason="bad"),
        ])
        self.db.commit()
        self.svc = FSRSService()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_next_keeps_due_priority_ratios_filters_and_quarantine(self):
        result = self.svc.get_next_questions(self.db, limit=20)
        ids = [q.id for q in result]
        self.assertEqual(len(result), 20)
        self.assertEqual(len(set(ids)), len(ids))
        self.assertFalse(set(ids) & {1, 2, 3})
        self.assertIn(6, ids)
        self.assertIn(9, ids)
        counts = Counter(q.question_type for q in result)
        self.assertEqual(counts, {"单选": 9, "多选": 7, "判断": 4})
        filtered = self.svc.get_next_questions(self.db, limit=12, subject="法律法规")
        self.assertTrue(all(q.subject == "法律法规" and q.id not in {1, 2, 3} for q in filtered))

    def test_mistakes_keep_priority_source_filter_and_quarantine(self):
        result = self.svc.get_mistake_questions(self.db, limit=20)
        self.assertEqual(len(result), 20)
        self.assertEqual(len({q.id for q in result}), len(result))
        self.assertFalse({q.id for q in result} & {1, 2, 3})
        self.assertIn(6, {q.id for q in result})
        filtered = self.svc.get_mistake_questions(self.db, limit=5, source="rare")
        self.assertTrue(filtered)
        self.assertTrue(all(q.source == "rare" and q.id not in {1, 2, 3} for q in filtered))

    def test_dense_draws_are_random_without_sql_random_sort(self):
        statements = []
        def watch(_conn, _cursor, statement, _params, _context, _executemany):
            statements.append(statement.upper())
        event.listen(self.engine, "before_cursor_execute", watch)
        random.seed(24680)
        try:
            seen = set()
            for _ in range(24):
                result = self.svc.get_next_questions(self.db, limit=20)
                seen.update(q.id for q in result)
            self.assertGreater(len(seen), 150, "draws must cover a broad pool")
            self.assertFalse(any("ORDER BY RANDOM()" in s for s in statements),
                             "dense candidate paths must avoid SQL random sort")
        finally:
            event.remove(self.engine, "before_cursor_execute", watch)

    def test_sparse_source_falls_back_to_unbiased_random_sql(self):
        ids = set()
        for _ in range(24):
            result = self.svc.get_next_questions(self.db, limit=2, source="rare")
            self.assertFalse({q.id for q in result} & {1, 2, 3})
            ids.update(q.id for q in result)
        self.assertGreaterEqual(len(ids), 2)


if __name__ == "__main__":
    unittest.main()
