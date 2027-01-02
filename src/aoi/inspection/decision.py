"""Quyết định ĐẠT / LỖI / CẦN KIỂM TRA cho từng ảnh, cho cả tấm, và sau khi QC xem.

Máy chỉ tìm ra các khung nghi lỗi. Ba hàm này biến các khung đó thành việc phải làm với bảng mạch,
nên sai ở đây là bảng hỏng lọt qua, hoặc bảng tốt bị giữ lại.
"""

from dataclasses import dataclass
from enum import Enum

from aoi.inspection.finding import Finding


class Verdict(str, Enum):
    PASS = "PASS"  # ĐẠT
    FAIL = "FAIL"  # LỖI
    REVIEW = "REVIEW"  # CẦN KIỂM TRA: máy không chắc, để QC xem


class BoxAction(str, Enum):
    CONFIRMED = "confirmed"  # QC bấm Đúng lỗi
    FALSE_ALARM = "false_alarm"  # QC bấm Báo nhầm


@dataclass(frozen=True)
class Thresholds:
    """Hai mức độ tin cậy, chỉnh được trên màn hình trạm. review_from không lớn hơn fail_from."""

    review_from: float  # từ mức này trở lên thì đáng để ý
    fail_from: float  # từ mức này trở lên thì coi là chắc chắn lỗi


def decide_image(findings: list[Finding], thresholds: Thresholds) -> Verdict:
    """Kết quả của MỘT ảnh, lấy theo khung nặng nhất. Đúng bằng ngưỡng thì tính vào mức nặng hơn.

    Khung không có độ tin cậy là CẦN KIỂM TRA: máy có nghi nhưng không nói được nghi tới đâu, nên để người quyết.
    Ảnh hỏng hoặc không căn được không tới hàm này, trạm đã chuyển thẳng sang CẦN KIỂM TRA.
    """
    scores = [f.confidence for f in findings]
    if any(s is not None and s >= thresholds.fail_from for s in scores):
        return Verdict.FAIL
    if any(s is None or s >= thresholds.review_from for s in scores):
        return Verdict.REVIEW
    return Verdict.PASS


def decide_board(images: list[Verdict], expected_images: int) -> Verdict:
    """Gộp kết quả các ảnh thành kết quả CẢ TẤM. images là các ảnh đã nhận, expected_images là số ảnh phải có.

    Một ảnh LỖI là đủ kết luận LỖI, kể cả khi còn thiếu ảnh khác. Chỉ ĐẠT khi đủ ảnh và ảnh nào cũng ĐẠT.
    """
    if Verdict.FAIL in images:
        return Verdict.FAIL
    # Xét riêng trường hợp không có ảnh: all([]) là True, nên quên dòng này thì tấm chưa chụp cũng thành ĐẠT.
    if not images or len(images) < expected_images:
        return Verdict.REVIEW
    return Verdict.PASS if all(v is Verdict.PASS for v in images) else Verdict.REVIEW


def decide_after_qc(box_actions: list[BoxAction | None], missed_count: int, image_done: bool) -> Verdict:
    """Kết quả của MỘT ảnh sau khi QC xem.

    box_actions: mỗi khung máy báo có một phần tử, None là QC chưa bấm. missed_count: số khung QC vẽ thêm.
    Có một lỗi thật là LỖI ngay. Chỉ ĐẠT khi QC đã xem hết mọi khung và bấm "Xem xong ảnh này".
    """
    if missed_count or BoxAction.CONFIRMED in box_actions:
        return Verdict.FAIL
    if image_done and None not in box_actions:
        return Verdict.PASS
    return Verdict.REVIEW
