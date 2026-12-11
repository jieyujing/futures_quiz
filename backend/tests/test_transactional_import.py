import sqlite3
import unittest

from app.services.transactional_import import import_verified


def question(n, title):
    return {"question_number": n, "question_type": "单选",
            "content": title, "options": {"A": "甲", "B": "乙", "C": "丙", "D": "丁"},
            "correct_answer": "A", "explanation": ""}


class TransactionalImportTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.execute("""CREATE TABLE questions (
            id INTEGER PRIMARY KEY, subject TEXT NOT NULL, source TEXT NOT NULL,
            question_type TEXT NOT NULL, question_number INTEGER,
            content TEXT NOT NULL, content_hash TEXT UNIQUE, options JSON,
            correct_answer TEXT NOT NULL, explanation TEXT)""")

    def tearDown(self):
        self.db.close()

    def test_dry_run_and_repeat_is_idempotent(self):
        items = [question(1, "题目一"), question(2, "题目二")]
        outcome = import_verified(self.db, items, "基础知识", "trial")
        self.assertEqual((outcome["inserted"], self.db.execute("SELECT count(*) FROM questions").fetchone()[0]), (0, 0))
        outcome = import_verified(self.db, items, "基础知识", "trial", apply=True)
        self.assertEqual(outcome["inserted"], 2)
        outcome = import_verified(self.db, items, "基础知识", "trial", apply=True)
        self.assertEqual(outcome["inserted"], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM questions").fetchone()[0], 2)

    def test_partial_write_rolls_back(self):
        with self.assertRaises(RuntimeError):
            import_verified(self.db, [question(1, "一"), question(2, "二")], "基础知识", "trial", apply=True, fail_after=1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM questions").fetchone()[0], 0)

    def test_conflict_leaves_no_changes(self):
        import_verified(self.db, [question(1, "一")], "基础知识", "trial", apply=True)
        change = {**question(2, "一"), "correct_answer": "B"}
        with self.assertRaises(ValueError):
            import_verified(self.db, [change, question(3, "三")], "基础知识", "trial", apply=True)
        self.assertEqual(self.db.execute("SELECT count(*) FROM questions").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
