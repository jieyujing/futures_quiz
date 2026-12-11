"""Verify grouped API statistics and bound the number of SQL round trips."""
import unittest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Question, LearningRecord, AnswerHistory, QuestionQualityExclusion
from app.api.import_api import list_sources
from app.api.questions import get_stats


class StatsQueryEfficiencyTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.db.add_all([
            Question(subject="基础知识", source="来源B", question_type="单选",
                     question_number=1, content="题目1", correct_answer="A", options={"A": "1"}),
            Question(subject="基础知识", source="来源A", question_type="多选",
                     question_number=2, content="题目2", correct_answer="AB", options={"A": "1", "B": "2"}),
            Question(subject="法律法规", source="来源B", question_type="判断",
                     question_number=3, content="题目3", correct_answer="A", options={"A": "正确", "B": "错误"}),
        ])
        self.db.commit()
        self.select_count = 0
        self.select_statements = []

        def watch(_conn, _cursor, statement, _params, _context, _executemany):
            if statement.lstrip().upper().startswith("SELECT"):
                self.select_count += 1
                self.select_statements.append(statement.upper())

        self.listener = watch
        event.listen(self.engine, "before_cursor_execute", watch)

    def tearDown(self):
        event.remove(self.engine, "before_cursor_execute", self.listener)
        self.db.close()
        self.engine.dispose()

    def test_source_counts_one_grouped_query(self):
        result = list_sources(db=self.db)
        self.assertEqual(
            {r["source"]: r["count"] for r in result},
            {"来源A": 1, "来源B": 2},
        )
        self.assertEqual(self.select_count, 1, "source counts must use one SQL round trip")

    def test_stats_uses_aggregates_without_loading_question_objects(self):
        result = get_stats(db=self.db)
        self.assertEqual(result.total, 3)
        self.assertEqual(result.by_subject, {"基础知识": 2, "法律法规": 1})
        self.assertEqual(result.by_type, {"单选": 1, "多选": 1, "判断": 1})
        self.assertLessEqual(self.select_count, 2, "stats should use no more than two grouped queries")
        self.assertTrue(all("GROUP BY" in s and "COUNT(" in s for s in self.select_statements),
                        "stats must aggregate in SQLite, not load all question ORM rows")

    def test_empty_database_has_same_api_contract(self):
        self.db.query(Question).delete()
        self.db.commit()
        self.select_count = 0
        self.assertEqual(list_sources(db=self.db), [])
        self.select_count = 0
        result = get_stats(db=self.db)
        self.assertEqual(result.total, 0)
        self.assertEqual(result.by_subject, {})
        self.assertEqual(result.by_type, {})


if __name__ == "__main__":
    unittest.main()
