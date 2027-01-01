"""Gọi ba hàm quyết định Quyền tự viết, sao cho trạm không dừng khi hàm còn trống hoặc bị lỗi."""

import logging
from dataclasses import dataclass

from aoi.inspection import decision
from aoi.inspection.decision import Thresholds, Verdict

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Decision:
    verdict: Verdict | None  # None: chưa có quyết định
    note: str | None = None


def call_rule(name: str, *args) -> Decision:
    """Hàm lỗi thì trả về "chưa có quyết định", không bao giờ tự đoán thành ĐẠT."""
    try:
        result = getattr(decision, name)(*args)
    except NotImplementedError:
        return Decision(None, f"Chưa viết hàm {name}")
    except Exception as error:
        log.exception("Hàm %s bị lỗi", name)
        return Decision(None, f"Hàm {name} bị lỗi: {type(error).__name__}: {error}")
    if not isinstance(result, Verdict):
        return Decision(None, f"Hàm {name} phải trả về Verdict, đang trả về {result!r}")
    return Decision(result)


def rules_status() -> dict[str, str | None]:
    """Tên từng hàm và lý do chưa dùng được, None là dùng được."""
    return {
        "decide_image": call_rule("decide_image", [], Thresholds(0.3, 0.7)).note,
        "decide_board": call_rule("decide_board", [], 0).note,
        "decide_after_qc": call_rule("decide_after_qc", [], 0, True).note,
    }
