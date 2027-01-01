"""Chấm trợ lý bằng bộ câu hỏi có đáp án, gồm cả câu mà sổ tay không trả lời được."""

from collections.abc import Callable
from dataclasses import dataclass

from aoi.assistant.answer import UNKNOWN, Answer


@dataclass(frozen=True)
class Question:
    text: str
    sections: tuple[str, ...]  # rỗng: phải nói không biết


@dataclass(frozen=True)
class Scored:
    question: Question
    answer: Answer

    @property
    def correct(self) -> bool:
        """Câu có đáp án: nguồn đầu tiên phải là một mục đúng. Câu bẫy: phải nói không biết."""
        if not self.question.sections:
            return self.answer.status == UNKNOWN
        return bool(self.answer.sources) and self.answer.sources[0].id in self.question.sections


def read_questions(rows: list[dict], known: set[str]) -> list[Question]:
    questions = [Question(r["q"], tuple(r["sections"])) for r in rows]
    for q in questions:
        if missing := set(q.sections) - known:
            raise ValueError(f"Câu hỏi '{q.text}' trỏ tới mục không có: {sorted(missing)}")
    return questions


def score(questions: list[Question], ask: Callable[[str], Answer]) -> list[Scored]:
    return [Scored(q, ask(q.text)) for q in questions]


def summary(results: list[Scored]) -> dict[str, tuple[int, int]]:
    """(số câu đúng, tổng) của câu có đáp án và của câu bẫy. Không gộp, vì hai kiểu sai có hậu quả khác nhau."""
    groups = {
        "answerable": [r for r in results if r.question.sections],
        "trap": [r for r in results if not r.question.sections],
    }
    return {name: (sum(r.correct for r in group), len(group)) for name, group in groups.items()}
