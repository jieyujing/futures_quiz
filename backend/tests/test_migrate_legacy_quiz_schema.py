import sqlite3
import unittest

from scripts.migrate_legacy_quiz_schema import migrate


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.execute("CREATE TABLE learning_records (id INTEGER PRIMARY KEY, question_id INTEGER)")
        self.db.execute("INSERT INTO learning_records VALUES (1, 42)")

    def tearDown(self):
        self.db.close()

    def test_dry_run_and_idempotent_apply(self):
        self.assertFalse(migrate(self.db)["changed"])
        self.assertEqual(len(self.db.execute("PRAGMA table_info(learning_records)").fetchall()), 2)
        self.assertTrue(migrate(self.db, apply=True)["changed"])
        self.assertFalse(migrate(self.db, apply=True)["changed"])
        self.assertEqual(self.db.execute("SELECT id,question_id,is_ignored FROM learning_records").fetchone(), (1, 42, 0))

    def test_missing_table_rejected(self):
        self.db.execute("DROP TABLE learning_records")
        with self.assertRaises(ValueError):
            migrate(self.db, apply=True)


if __name__ == "__main__":
    unittest.main()
