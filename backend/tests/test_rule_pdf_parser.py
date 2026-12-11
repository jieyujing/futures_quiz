import unittest

from app.services.rule_pdf_parser import parse_text


def fixture(answer="A", extra=""):
    return (
        "1.(选择题)\n测试题目\nA.\n甲\nB.\n乙\nC.\n丙\nD.\n丁\n"
        f"回答错误\n正确答案\n{answer}\n题目解析\n解析文本\n{extra}"
    )


class TestRulePdfParser(unittest.TestCase):
    def test_complete_question(self):
        r = parse_text(fixture())
        self.assertEqual((r.headings, len(r.questions), r.unresolved), (1, 1, []))
        self.assertEqual(r.questions[0]["correct_answer"], "A")
        self.assertEqual(r.questions[0]["options"]["D"], "丁")

    def test_missing_answer_fails_closed(self):
        r = parse_text(fixture().replace("正确答案\nA\n", ""))
        self.assertEqual(len(r.questions), 0)
        self.assertEqual(r.unresolved[0]["reason"], "missing_answer")

    def test_incomplete_option_fails_closed(self):
        r = parse_text(fixture().replace("C.\n丙\n", ""))
        self.assertEqual(len(r.questions), 0)
        self.assertEqual(r.unresolved[0]["reason"], "incomplete_options")

    def test_multiselect(self):
        r = parse_text(fixture("AC"))
        self.assertEqual(r.questions[0]["question_type"], "多选")

    def test_page_number_before_option(self):
        r = parse_text(fixture().replace("A.\n甲", "5A.\n甲"))
        self.assertEqual(len(r.questions), 1)

    def test_watermark_between_answer_and_label(self):
        text = fixture().replace("正确答案\nA", "正确答案\n考前包过押题请咨询 sample\n75A")
        r = parse_text(text)
        self.assertEqual(len(r.questions), 1)
        self.assertEqual(r.questions[0]["correct_answer"], "A")

    def test_missing_number_is_not_complete(self):
        text = fixture().replace("1.(选择题)", "2.(选择题)")
        result = parse_text(text)
        self.assertEqual(len(result.questions), 1)
        self.assertFalse(result.complete)

    def test_judgment_two_options(self):
        text = fixture().replace("(选择题)", "(判断题)").replace("C.\n丙\nD.\n丁\n", "")
        r = parse_text(text)
        self.assertEqual(len(r.questions), 1)
        self.assertEqual(r.questions[0]["question_type"], "判断")


if __name__ == "__main__":
    unittest.main()
