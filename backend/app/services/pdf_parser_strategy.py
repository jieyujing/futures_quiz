"""PDF 解析策略模块

使用 Strategy 模式支持多种 PDF 题库解析方式：
1. LLM 智能解析（默认）
2. 用户自定义正则模板
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import re
import json


class PDFParseStrategy(ABC):
    """PDF 解析策略接口"""

    @abstractmethod
    def parse(self, text: str) -> List[Dict]:
        """
        从 PDF 文本提取题目

        Args:
            text: PDF 提取的文本内容

        Returns:
            题目列表，每题包含:
            - question_type: 单选/多选/判断
            - question_number: 题号
            - content: 题目内容
            - options: 选项字典
            - correct_answer: 正确答案
            - explanation: 解析
        """
        pass

    @classmethod
    def name(cls) -> str:
        """策略名称，用于 API 选择"""
        return cls.__name__.lower().replace("strategy", "").replace("parser", "")


class LLMParseStrategy(PDFParseStrategy):
    """LLM 智能解析策略（默认）"""

    def __init__(self, model: str = None, base_url: str = None, api_key: str = None):
        from openai import OpenAI
        from ..core.config import settings

        self.client = OpenAI(
            base_url=base_url or settings.OPENAI_BASE_URL,
            api_key=api_key or settings.OPENAI_API_KEY
        )
        self.model = model or settings.OPENAI_MODEL

    def parse(self, text: str) -> List[Dict]:
        """使用 LLM 解析题目"""
        if len(text) > 5000:
            return self._parse_long_text(text)
        return self._parse_single(text)

    def _parse_single(self, text: str) -> List[Dict]:
        """解析单个文本块"""
        prompt = self._build_prompt(text)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的题库解析助手。请严格按照 JSON 格式返回结果。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=16000,
                timeout=300.0
            )

            content = response.choices[0].message.content
            return self._parse_response(content)

        except Exception as e:
            print(f"LLM 解析失败: {e}")
            return []

    def _parse_long_text(self, text: str) -> List[Dict]:
        """分割长文本处理"""
        parts = re.split(r'\n(?=\d+[\.\、]\s)', text)
        parts = [p.strip() for p in parts if p.strip()]

        if len(parts) < 2:
            chunk_len = 4000
            parts = [text[i:i+chunk_len] for i in range(0, len(text), chunk_len)]

        all_questions = []
        chunk_size = 10
        chunks = []
        current_chunk = []

        for part in parts:
            current_chunk.append(part)
            if len(current_chunk) >= chunk_size:
                chunks.append("\n".join(current_chunk))
                current_chunk = []

        if current_chunk:
            chunks.append("\n".join(current_chunk))

        for chunk in chunks:
            try:
                questions = self._parse_single(chunk)
                all_questions.extend(questions)
            except Exception:
                pass

        return all_questions

    def _build_prompt(self, text: str) -> str:
        return f"""请从以下文本中提取所有题目，返回 JSON 数组格式。

每道题目格式：
{{
  "question_type": "单选|多选|判断",
  "question_number": 题号数字,
  "content": "题目内容",
  "options": {{\"A\": \"...\", \"B\": \"...\", \"C\": \"...\", \"D\": \"...\"}},
  "correct_answer": "正确答案（单选如A，多选如ABC，判断用A表示正确B表示错误）",
  "explanation": "解析内容"
}}

注意事项：
1. 判断题选项固定为 {{\"A\": \"正确\", \"B\": \"错误\"}}
2. 多选题答案合并如 "ABC"
3. 解析取"名师解析"或"解析"后的完整内容
4. 只返回 JSON 数组，不要其他内容

待解析文本：
{text}"""

    def _parse_response(self, content: str) -> List[Dict]:
        """解析 LLM 返回的 JSON"""
        json_match = re.search(r'\[\s*\{.*\}\s*\]', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return []

    @classmethod
    def name(cls) -> str:
        return "llm"


class CustomTemplateStrategy(PDFParseStrategy):
    """用户自定义正则模板解析策略"""

    def __init__(
        self,
        question_pattern: str,
        option_pattern: str,
        answer_pattern: str,
        explanation_pattern: str = None,
        question_type: str = "单选"
    ):
        """
        Args:
            question_pattern: 题目匹配正则，需捕获题号和内容
            option_pattern: 选项匹配正则，需捕获选项字母和内容
            answer_pattern: 答案匹配正则，需捕获答案
            explanation_pattern: 解析匹配正则（可选）
            question_type: 默认题型
        """
        self.question_re = re.compile(question_pattern, re.MULTILINE)
        self.option_re = re.compile(option_pattern, re.MULTILINE)
        self.answer_re = re.compile(answer_pattern, re.MULTILINE)
        self.explanation_re = re.compile(explanation_pattern, re.MULTILINE) if explanation_pattern else None
        self.default_type = question_type

    def parse(self, text: str) -> List[Dict]:
        """使用用户模板解析"""
        questions = []

        # 找所有题目
        for match in self.question_re.finditer(text):
            groups = match.groups()
            question_number = int(groups[0]) if groups[0] else None
            content = groups[1].strip() if len(groups) > 1 else ""

            # 从当前位置向后找选项和答案
            start_pos = match.end()
            end_pos = start_pos + 1000  # 每题最多取1000字符

            chunk = text[start_pos:end_pos]

            # 提取选项
            options = {}
            for opt_match in self.option_re.finditer(chunk):
                opt_letter = opt_match.group(1)
                opt_content = opt_match.group(2).strip()
                options[opt_letter] = opt_content

            # 提取答案
            answer = ""
            ans_match = self.answer_re.search(chunk)
            if ans_match:
                answer = ans_match.group(1).strip()

            # 提取解析
            explanation = ""
            if self.explanation_re:
                exp_match = self.explanation_re.search(chunk)
                if exp_match:
                    explanation = exp_match.group(1).strip()

            # 判断题型
            q_type = self.default_type
            if len(options) == 2 and set(options.keys()) == {"A", "B"}:
                if "正确" in options.get("A", "") or "错误" in options.get("B", ""):
                    q_type = "判断"
            elif len(answer) > 1:
                q_type = "多选"

            questions.append({
                "question_type": q_type,
                "question_number": question_number,
                "content": content,
                "options": options,
                "correct_answer": answer,
                "explanation": explanation
            })

        return questions

    @classmethod
    def name(cls) -> str:
        return "custom"


class PDFParserRegistry:
    """策略注册表"""

    _strategies: Dict[str, PDFParseStrategy] = {}

    @classmethod
    def register(cls, strategy: PDFParseStrategy) -> None:
        """注册策略"""
        cls._strategies[strategy.name()] = strategy

    @classmethod
    def get(cls, name: str) -> Optional[PDFParseStrategy]:
        """获取策略"""
        return cls._strategies.get(name)

    @classmethod
    def available(cls) -> List[str]:
        """列出可用策略"""
        return list(cls._strategies.keys())

    @classmethod
    def create_custom(cls, template: Dict) -> CustomTemplateStrategy:
        """从模板配置创建自定义策略"""
        return CustomTemplateStrategy(
            question_pattern=template.get("question_pattern", r"(\d+)[\.\、]\s*(.+?)(?=\n[A-D]\.)"),
            option_pattern=template.get("option_pattern", r"([A-D])[\.\、]\s*(.+?)(?=\n[A-D]|正确答案|解析)"),
            answer_pattern=template.get("answer_pattern", r"正确答案[：:]\s*([A-D]+)"),
            explanation_pattern=template.get("explanation_pattern"),
            question_type=template.get("question_type", "单选")
        )


# 默认注册 LLM 策略
PDFParserRegistry.register(LLMParseStrategy())