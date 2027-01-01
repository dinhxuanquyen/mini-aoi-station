"""Chấm trợ lý bằng bộ câu hỏi trong configs/assistant_questions*.yaml.

python scripts/eval_assistant.py          # chỉ phần tìm trong sổ tay, không cần khóa API
python scripts/eval_assistant.py --llm    # gọi LLM thật, TỐN TIỀN: mỗi câu hỏi tối đa một lần gọi
"""

import argparse
import sys

import yaml

from _common import ROOT, STEP7_DIR

sys.path.insert(0, str(ROOT / "backend"))

from aoi.assistant.evaluation import read_questions, score, summary
from app.core.config import load_settings
from app.services.assistant import Assistant

NAMES = {
    "tune": "Câu dùng để chọn giới hạn",
    "check": "Câu để riêng để chấm",
    "mine": "Câu hỏi của Quyền",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--llm", action="store_true")
    use_llm = parser.parse_args().llm

    assistant = Assistant(load_settings())
    if not use_llm:
        assistant.llm = None
    elif assistant.llm is None:
        sys.exit(f"Chưa bật được LLM: {assistant.llm_problem or 'chưa có LLM_API_KEY trong .env'}")

    known = {p.id for p in assistant.passages()}
    rows = {}
    for name in ("assistant_questions.yaml", "assistant_questions_mine.yaml"):
        rows |= yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))

    mode = f"có LLM, model {assistant.llm.model}" if use_llm else "không có LLM, chỉ tìm trong sổ tay"
    lines = [f"# Chấm trợ lý: {mode}", "", "| Bộ câu hỏi | Tìm đúng mục | Câu bẫy: nói không biết |", "|---|---|---|"]
    mistakes = []
    for group, name in NAMES.items():
        questions = read_questions(rows.get(group) or [], known)
        if not questions:
            lines.append(f"| {name} | chưa có câu hỏi | chưa có câu hỏi |")
            continue
        results = score(questions, assistant.ask)
        cells = [f"{right}/{total}" for right, total in summary(results).values()]
        lines.append(f"| {name} | {' | '.join(cells)} |")
        mistakes += [(name, r) for r in results if not r.correct]
    lines += ["", "## Câu trả lời sai", ""]
    for name, r in mistakes:
        expected = ", ".join(r.question.sections) or "không biết"
        got = ", ".join(p.id for p in r.answer.sources) or "không biết"
        lines.append(f"- {r.question.text} Phải là {expected}, máy đưa {got}. ({name})")
    if use_llm:
        lines += ["", "Bảng này chỉ chấm nguồn được dẫn. Câu chữ của LLM đúng hay sai vẫn phải đọc bằng mắt."]

    text = "\n".join(lines)
    print(text)
    STEP7_DIR.mkdir(parents=True, exist_ok=True)
    target = STEP7_DIR / ("assistant_eval_llm.md" if use_llm else "assistant_eval.md")
    target.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
