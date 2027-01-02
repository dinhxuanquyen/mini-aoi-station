"""Tìm mục sổ tay khớp câu hỏi bằng BM25, không cần mạng và không cần khóa API.

BM25 cho điểm cao khi mục có nhiều từ của câu hỏi, và từ hiếm được tính nặng hơn từ hay gặp.
"""

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from aoi.assistant.handbook import Passage
from aoi.data.defect_names import DEFECT_NAMES

K1, B = 1.5, 0.75  # giá trị hay dùng của BM25
HEADING_WEIGHT = 3  # từ trong tên quy trình và tên mục được tính như xuất hiện chừng này lần

# Từ dùng để hỏi hoặc để nối câu, không cho biết câu hỏi nói về chuyện gì.
STOPWORDS = frozenset(
    """là và của có không thì mà ở cho với được bị các những một này đó kia ra vào lên xuống đi đến từ trong ngoài
    gì nào sao ai đâu mấy bao nhiêu thế làm tôi mình em anh chị bạn ơi ạ nhé hả vậy hay hoặc nếu khi lúc để về theo
    như đã đang sẽ cần phải nên muốn hỏi xin vui lòng giúp biết cách việc cái con chiếc thấy còn cũng rồi
    i a an the is are do does what how when who where should can to of in on for""".split()
)


def fold(text: str) -> str:
    """Bỏ dấu tiếng Việt: "cong chân" thành "cong chan"."""
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _aliases() -> list[tuple[re.Pattern, str]]:
    """Hỏi bằng tên tiếng Trung hoặc tiếng Anh thì hiểu như tên tiếng Việt."""
    pairs = []
    for name in DEFECT_NAMES.values():
        for zh in name.zh.split("/"):
            pairs.append((re.compile(re.escape(zh)), f" {name.vi} "))
        pairs.append((re.compile(rf"\b{re.escape(name.en)}\b"), f" {name.vi} "))
    for other, class_id in (("缺件", 1), (r"\b(?:solder )?bridg(?:e|ing)\b", 2), ("脚翘", 3)):
        pairs.append((re.compile(other), f" {DEFECT_NAMES[class_id].vi} "))
    return pairs


ALIASES = _aliases()


def words(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text).lower()
    for pattern, name in ALIASES:
        text = pattern.sub(name, text)
    return re.findall(r"\w+", text)


def terms(tokens: list[str]) -> list[str]:
    """Thêm cặp từ đứng cạnh nhau, vì nhiều từ tiếng Việt gồm hai tiếng: "thiếc thừa" khác "thừa chân"."""
    return tokens + [f"{a} {b}" for a, b in zip(tokens, tokens[1:], strict=False)]


@dataclass(frozen=True)
class Hit:
    passage: Passage
    score: float
    coverage: float  # phần câu hỏi có mặt trong mục này, từ 0 đến 1; từ hiếm tính nặng hơn


class _Index:
    def __init__(self, passages: list[Passage], folded: bool):
        self.passages, self.folded = passages, folded
        self.stopwords = STOPWORDS
        if folded:
            # "đến" là từ nối nhưng "đèn" thì không, mà bỏ dấu đều thành "den". Trùng như vậy thì giữ lại.
            content = {w for p in passages for w in words(f"{p.title} {p.heading} {p.text}") if w not in STOPWORDS}
            self.stopwords = {fold(w) for w in STOPWORDS} - {fold(w) for w in content}
        self.counts = []
        for p in passages:
            count = Counter(terms(self.tokens(p.text)))
            for part in (p.title, p.heading):
                for term in terms(self.tokens(part)):
                    count[term] += HEADING_WEIGHT
            self.counts.append(count)
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / max(1, len(self.lengths))
        self.found_in = Counter(term for c in self.counts for term in c)

    def tokens(self, text: str) -> list[str]:
        found = [fold(w) for w in words(text)] if self.folded else words(text)
        return [w for w in found if w not in self.stopwords]

    def idf(self, term: str) -> float:
        n = self.found_in[term]
        return math.log(1 + (len(self.passages) - n + 0.5) / (n + 0.5))

    def search(self, question: str) -> list[Hit]:
        tokens = list(dict.fromkeys(self.tokens(question)))
        wanted = list(dict.fromkeys(terms(self.tokens(question))))
        total = sum(self.idf(t) for t in tokens)
        hits = []
        for passage, count, length in zip(self.passages, self.counts, self.lengths, strict=True):
            norm = K1 * (1 - B + B * length / self.average)
            score = sum(self.idf(t) * count[t] * (K1 + 1) / (count[t] + norm) for t in wanted if t in count)
            if score > 0:
                # Từ không có ở đâu trong sổ tay vẫn nằm trong total, nên câu hỏi lạc đề có coverage thấp.
                hits.append(Hit(passage, score, sum(self.idf(t) for t in tokens if t in count) / total))
        return sorted(hits, key=lambda h: (-h.score, h.passage.id))


class HandbookSearch:
    def __init__(self, passages: list[Passage]):
        self.passages = {p.id: p for p in passages}
        self._exact, self._folded = _Index(passages, folded=False), _Index(passages, folded=True)

    def search(self, question: str, limit: int = 3) -> list[Hit]:
        """Câu hỏi gõ không dấu thì so không dấu. Có dấu thì so đúng dấu, vì "lỗ" khác "lô"."""
        lowered = unicodedata.normalize("NFC", question).lower()
        index = self._folded if fold(lowered) == lowered else self._exact
        return index.search(question)[:limit]
