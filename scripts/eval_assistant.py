"""Chấm trợ lý bằng bộ câu hỏi trong configs/assistant_questions*.yaml.

python scripts/eval_assistant.py          # chỉ phần tìm trong sổ tay, không cần khóa API
python scripts/eval_assistant.py --llm    # gọi LLM đặt trong .env. Dịch vụ bên ngoài thì TỐN TIỀN
"""

import argparse
import sys
import time
from statistics import median

import yaml

from _common import ASSISTANT_DIR, ROOT

sys.path.insert(0, str(ROOT / "backend"))

from aoi.assistant.answer import ANSWERED, EXTRACT
from aoi.assistant.evaluation import read_questions, score, summary
from app.core.config import load_settings
from app.services.assistant import Assistant

NAMES = {
    "tune": "Câu dùng để chọn giới hạn",
    "check": "Câu để riêng để chấm",
    "mine": "Câu hỏi do người khác soạn",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--llm", action="store_true")
    use_llm = parser.parse_args().llm

    assistant = Assistant(load_settings())
    if not use_llm:
        assistant.llm = None
    elif assistant.llm is None:
        sys.exit(f"Chưa bật được LLM: {assistant.llm_problem or 'chưa đặt LLM_PROVIDER trong .env'}")

    known = {p.id for p in assistant.passages()}
    rows = {}
    for name in ("assistant_questions.yaml", "assistant_questions_mine.yaml"):
        rows |= yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))

    mode = f"có LLM, model {assistant.llm.model}" if use_llm else "không có LLM, chỉ tìm trong sổ tay"
    lines = [f"# Chấm trợ lý: {mode}", "", "| Bộ câu hỏi | Tìm đúng mục | Câu bẫy: nói không biết |", "|---|---|---|"]
    mistakes, answers, seconds = [], [], []

    def ask(question: str):
        start = time.perf_counter()
        result = assistant.ask(question)
        if result.status == ANSWERED or result.note:
            seconds.append(time.perf_counter() - start)
        if use_llm:
            print(
                f"{time.perf_counter() - start:6.1f} giây  {result.status:8}  {question}", file=sys.stderr, flush=True
            )
        return result

    for group, name in NAMES.items():
        questions = read_questions(rows.get(group) or [], known)
        if not questions:
            lines.append(f"| {name} | chưa có câu hỏi | chưa có câu hỏi |")
            continue
        results = score(questions, ask)
        cells = [f"{right}/{total}" for right, total in summary(results).values()]
        lines.append(f"| {name} | {' | '.join(cells)} |")
        mistakes += [(name, r) for r in results if not r.correct]
        answers += results
    lines += ["", "## Câu trả lời sai", ""]
    for name, r in mistakes:
        expected = ", ".join(r.question.sections) or "không biết"
        got = ", ".join(p.id for p in r.answer.sources) or "không biết"
        lines.append(f"- {r.question.text} Phải là {expected}, máy đưa {got}. ({name})")
    if use_llm:
        written = [r for r in answers if r.answer.status == ANSWERED]
        dropped = [r for r in answers if r.answer.status == EXTRACT]
        lines += [
            "",
            "## LLM viết gì",
            "",
            "Bảng trên chỉ chấm nguồn được dẫn. Câu chữ đúng hay sai phải đọc bằng mắt.",
        ]
        lines += [f"LLM viết được {len(written)} câu, {len(dropped)} câu bị bỏ và thay bằng nguyên văn sổ tay."]
        if seconds:
            lines += [f"Mỗi câu chờ khoảng {median(seconds):.1f} giây (trung vị), lâu nhất {max(seconds):.1f} giây."]
        lines += [""]
        for r in written:
            said = " ".join(f"{s.text} [{s.source}]" for s in r.answer.statements)
            lines.append(f"- **{r.question.text}** {said}")
        lines += [f"- **{r.question.text}** (bị bỏ) {r.answer.note}" for r in dropped]

    text = "\n".join(lines)
    print(text)
    ASSISTANT_DIR.mkdir(parents=True, exist_ok=True)
    target = ASSISTANT_DIR / ("assistant_eval_llm.md" if use_llm else "assistant_eval.md")
    target.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
