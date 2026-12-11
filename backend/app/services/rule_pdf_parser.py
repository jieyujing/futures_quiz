"""Conservative, rule-first parser for the website-exported text PDF format.

Only produces structurally validated records; factual accuracy needs separate QA. Unknown/ambiguous layouts remain
unresolved for manual review or an opt-in LLM fallback.
"""
import re
from dataclasses import dataclass, field

QUESTION_START = re.compile(r"(?m)^(\d{1,3})\.\(([^\n)]{1,30})\)\s*$")
OPTION_START = re.compile(r"(?m)^([A-D])\.[ \t]*")
ANSWER = re.compile(r"正确答案\s*\n\s*([A-D]{1,4})(?=\s|$)")
NOISE = re.compile(r"^(?:首页热门.*|网站首页.*|【\d+月.*|藏收藏本题|纠题目纠错|记试题笔记|回答错误|回答正确|确定|考前包过押题.*|➷关注乐橙网.*)$")


@dataclass
class ParseReport:
    questions: list[dict] = field(default_factory=list)
    unresolved: list[dict] = field(default_factory=list)
    headings: int = 0

    @property
    def complete(self) -> bool:
        numbers = [q["question_number"] for q in self.questions]
        return (
            self.headings > 0
            and not self.unresolved
            and len(numbers) == self.headings
            and numbers == list(range(1, len(numbers) + 1))
        )


def _clean(lines: str) -> str:
    return "\n".join(
        line.strip()
        for line in lines.splitlines()
        if line.strip() and not NOISE.fullmatch(line.strip())
    ).strip()


def parse_text(text: str) -> ParseReport:
    """Parse only questions with exactly one answer and four complete options."""
    result = ParseReport()
    # Page numbers can be joined to the first option of a PDF page (e.g. 5A.).
    text = re.sub(r"(?m)^\d{1,3}(?=[A-D]\.)", "", text)
    # Watermark and the following PDF page number may split an answer label.
    text = re.sub(r"(?m)^考前包过押题[^\n]*\n\d{1,3}(?=[A-D]\s*(?:\n|$))", "", text)
    # Watermarks can sit between an answer label and the answer glyph.
    text = re.sub(r"(?m)^考前包过押题[^\n]*\n", "", text)
    text = re.sub(r"考前包过押题加微信Yuan\d+获取", "", text)
    matches = list(QUESTION_START.finditer(text))
    result.headings = len(matches)
    for i, match in enumerate(matches):
        number = int(match.group(1))
        block = text[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(text)]
        ans = ANSWER.search(block)
        before_answer = block[:ans.start()] if ans else block
        options = list(OPTION_START.finditer(before_answer))
        issue = None
        is_judgment = "判断" in match.group(2)
        expected = list("AB") if is_judgment else list("ABCD")
        if not ans:
            issue = "missing_answer"
        elif len(options) != len(expected) or [m.group(1) for m in options] != expected:
            issue = "incomplete_options"
        if issue:
            result.unresolved.append({"number": number, "reason": issue})
            continue
        content = _clean(before_answer[:options[0].start()])
        choices = {
            option.group(1): _clean(before_answer[option.end():options[j + 1].start() if j + 1 < len(options) else len(before_answer)])
            for j, option in enumerate(options)
        }
        answer = ans.group(1)
        if not content or any(not value for value in choices.values()) or len(set(answer)) != len(answer):
            result.unresolved.append({"number": number, "reason": "invalid_content_or_answer"})
            continue
        explain = block[ans.end():].split("题目解析", 1)
        result.questions.append({
            "question_number": number,
            "question_type": "判断" if is_judgment else ("多选" if len(answer) > 1 else "单选"),
            "content": content,
            "options": choices,
            "correct_answer": "".join(sorted(answer)),
            "explanation": _clean(explain[1]) if len(explain) > 1 else "",
        })
    seen = set()
    for q in result.questions:
        n = q["question_number"]
        if n in seen:
            result.unresolved.append({"number": n, "reason": "duplicate_question_number"})
        seen.add(n)
    return result
