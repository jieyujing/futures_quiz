import sqlite3
import unittest

from scripts.repair_question_quality import anomaly, explanation_confirms_answer, execute, plan


def row(id, question_type, answer, explanation, options=None):
    if options is None:
        options = '{"A":"甲","B":"乙","C":"丙","D":"丁"}'
    return {"id": id, "question_type": question_type, "correct_answer": answer,
            "explanation": explanation, "options": options}


class RepairQualityTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("""CREATE TABLE questions(
          id INTEGER PRIMARY KEY,question_type TEXT,correct_answer TEXT,options TEXT,explanation TEXT)""")
        self.db.execute("CREATE TABLE learning_records(id INTEGER PRIMARY KEY,question_id INTEGER REFERENCES questions(id))")
        self.db.execute("CREATE TABLE answer_history(id INTEGER PRIMARY KEY,question_id INTEGER REFERENCES questions(id))")

    def tearDown(self):
        self.db.close()

    def test_explicit_explanation_required(self):
        a = row(1, "单选", "AB", "故本题选A、B选项")
        b = row(2, "多选", "A", "理由未知")
        x = plan([a, b])
        self.assertEqual(x["updated_types"], [(1, "单选", "多选")])
        self.assertEqual(len(x["exclusions"]), 1)

    def test_backup_safe_idempotent_and_preserves_learning(self):
        self.db.execute("INSERT INTO questions VALUES (1,'单选','AB',?,'故本题选A、B选项')", ('{"A":"甲","B":"乙","C":"丙","D":"丁"}',))
        self.db.execute("INSERT INTO questions VALUES (2,'多选','A',?,'未提及答案')", ('{"A":"甲","B":"乙","C":"丙","D":"丁"}',))
        self.db.execute("INSERT INTO learning_records VALUES (1,1)")
        self.db.execute("INSERT INTO answer_history VALUES (1,2)")
        self.assertEqual(execute(self.db)["type_corrections"], 1)
        self.assertEqual(self.db.execute("SELECT question_type FROM questions WHERE id=1").fetchone()[0], "单选")
        self.assertEqual(execute(self.db, apply=True)["type_corrections"], 1)
        self.assertEqual(execute(self.db, apply=True)["type_corrections"], 0)
        self.assertEqual(self.db.execute("SELECT question_type FROM questions WHERE id=1").fetchone()[0], "多选")
        self.assertEqual(self.db.execute("SELECT count(*) FROM question_quality_exclusions").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM learning_records").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM answer_history").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
