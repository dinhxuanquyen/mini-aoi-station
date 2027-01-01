"""Ghép tìm kiếm với LLM và chặn câu trả lời không có căn cứ.

Ba kết quả có thể có:
  answered  LLM viết câu trả lời, từng ý đã được đối chiếu với đoạn trích trong sổ tay
  extract   không dùng LLM, đưa nguyên văn mục sổ tay khớp nhất
  unknown   sổ tay không có, nói là không biết
"""

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Protocol

from aoi.assistant.handbook import Passage
from aoi.assistant.search import HandbookSearch, Hit

ANSWERED, EXTRACT, UNKNOWN = "answered", "extract", "unknown"
MIN_QUOTE = 12  # trích ngắn hơn chừng này ký tự thì gần như chỗ nào cũng khớp


class LlmError(RuntimeError):
    """Không lấy được câu trả lời dùng được từ LLM."""


@dataclass(frozen=True)
class AssistantConfig:
    min_coverage: float = 0.5  # câu hỏi có ít từ nằm trong sổ tay hơn mức này thì coi là không biết
    passages_for_llm: int = 4
    max_extracts: int = 2


@dataclass(frozen=True)
class Statement:
    """Một ý trong câu trả lời. quote là đoạn chép nguyên văn từ mục source."""

    text: str
    source: str
    quote: str


@dataclass(frozen=True)
class Draft:
    """Câu trả lời thô của LLM. Danh sách rỗng nghĩa là LLM thấy tài liệu không trả lời được."""

    statements: tuple[Statement, ...]


class Llm(Protocol):
    def draft(self, question: str, passages: list[Passage]) -> Draft: ...


@dataclass(frozen=True)
class Answer:
    status: str
    statements: tuple[Statement, ...] = ()
    sources: tuple[Passage, ...] = field(default=())
    note: str | None = None  # vì sao LLM không được dùng cho câu này


def _flat(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).lower().split())


def _numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)*", text)}


def problem_with(statement: Statement, passages: dict[str, Passage], question: str) -> str | None:
    """Lý do một ý không đáng tin, None là đạt. Đây là kiểm tra máy móc, không hiểu nghĩa của câu."""
    source = passages.get(statement.source)
    if source is None:
        return f"dẫn nguồn không được đưa cho LLM: {statement.source}"
    quote = _flat(statement.quote)
    if len(quote) < MIN_QUOTE or quote not in _flat(source.text):
        return f"đoạn trích không có trong {statement.source}"
    if extra := _numbers(statement.text) - _numbers(source.text) - _numbers(question):
        return f"có số không nằm trong {statement.source}: {', '.join(sorted(extra))}"
    return None


def _extract(hits: list[Hit], config: AssistantConfig, note: str | None) -> Answer:
    # Chỉ kèm mục thứ hai khi nó khớp gần bằng mục đầu.
    close = [h.passage for h in hits if h.coverage >= config.min_coverage and h.score >= 0.8 * hits[0].score]
    return Answer(EXTRACT, sources=tuple(close[: config.max_extracts]), note=note)


def answer(question: str, search: HandbookSearch, llm: Llm | None, config: AssistantConfig) -> Answer:
    hits = search.search(question, config.passages_for_llm)
    if not hits or hits[0].coverage < config.min_coverage:
        return Answer(UNKNOWN)
    if llm is None:
        return _extract(hits, config, note=None)

    passages = {h.passage.id: h.passage for h in hits}
    try:
        statements = llm.draft(question, list(passages.values())).statements
    except LlmError as error:
        return _extract(hits, config, note=f"LLM không trả lời được ({error}), nên chỉ đưa nguyên văn sổ tay")
    if not statements:
        return Answer(UNKNOWN)
    for statement in statements:
        if problem := problem_with(statement, passages, question):
            return _extract(hits, config, note=f"Bỏ câu trả lời của LLM vì {problem}")
    cited = dict.fromkeys(s.source for s in statements)
    return Answer(ANSWERED, statements, tuple(passages[i] for i in cited))
