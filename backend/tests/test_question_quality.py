import unittest

from app.services.question_quality import audit_questions, content_hash, validate_question


def q(answer="A"):
    return {
        "question_number": 1,
        "question_type": "单选",
        "content": "测试\n题目",
        "options": {"A": "甲", "B": "乙", "C": "丙", "D": "丁"},
        "correct_answer": answer,
    }


class QuestionQualityTests(unittest.TestCase):
    def test_hash_ignores_whitespace(self):
        self.assertEqual(content_hash("测试 \n题目"), content_hash("测试题目"))

    def test_missing_answer_rejected(self):
        self.assertIn("invalid_answer", validate_question(q("")))

    def test_legacy_null_hash_still_deduplicates(self):
        old = {**q(), "content_hash": None}
        result = audit_questions([q()], [old])
        self.assertEqual(result["duplicates"], [1])
        self.assertEqual(result["new"], [])

    def test_same_stem_different_answer_is_conflict(self):
        self.assertEqual(audit_questions([q("B")], [q()])["conflicts"], [1])

    def test_reordered_options_with_same_correct_text_deduplicates(self):
        incoming = {**q("B"), "options": {"A": "乙", "B": "甲", "C": "丙", "D": "丁"}}
        result = audit_questions([incoming], [q()])
        self.assertEqual(result["duplicates"], [1])
        self.assertEqual(result["conflicts"], [])

    def test_same_stem_different_options_is_conflict(self):
        old = {**q(), "options": {"A": "更改", "B": "乙", "C": "丙", "D": "丁"}}
        self.assertEqual(audit_questions([q()], [old])["conflicts"], [1])


if __name__ == "__main__":
    unittest.main()
