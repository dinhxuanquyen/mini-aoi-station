"""BÀI TỰ VIẾT 3: quyết định ĐẠT / LỖI / CẦN KIỂM TRA.

Chạy test của bài này:  pytest tests/exercises/test_decision.py
Viết lần lượt từ trên xuống. Khi hàm còn trống, trạm vẫn chạy và hiện "Chưa có quyết định".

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
    """Kết quả của MỘT ảnh nhỏ, dựa vào các khung máy tìm ra.

    Ví dụ với review_from = 0.3, fail_from = 0.7:
      không có khung nào              ->  ĐẠT
      một khung 0.10                  ->  ĐẠT
      một khung 0.50                  ->  CẦN KIỂM TRA
      một khung 0.90                  ->  LỖI
      hai khung 0.50 và 0.90          ->  LỖI
      đúng bằng 0.30 / đúng bằng 0.70 ->  CẦN KIỂM TRA / LỖI

    Khung của B1 có confidence là None. Bạn phải tự chọn: coi là LỖI hay CẦN KIỂM TRA?
    Test chấp nhận cả hai, miễn không phải ĐẠT. Ghi lý do vào chú thích, đó là câu hỏi phỏng vấn hay gặp.

    Ảnh hỏng hoặc thiếu ảnh mẫu không tới được hàm này: trạm đã tự chuyển sang CẦN KIỂM TRA.
    """
    raise NotImplementedError("Quyền tự viết hàm này")


def decide_board(images: list[Verdict], expected_images: int) -> Verdict:
    """Gộp kết quả các ảnh nhỏ thành kết quả CẢ BẢNG.

    images: kết quả của những ảnh đã nhận được. expected_images: số ảnh bảng này phải có.

    Ví dụ:
      đủ ảnh, tất cả ĐẠT                     ->  ĐẠT
      đủ ảnh, có một ảnh LỖI                 ->  LỖI
      đủ ảnh, có ảnh CẦN KIỂM TRA, không LỖI ->  CẦN KIỂM TRA
      thiếu ảnh, các ảnh đã nhận đều ĐẠT     ->  CẦN KIỂM TRA

    Gợi ý: bảng không nhận được ảnh nào thì sao? Trong Python, all([]) trả về gì?
    """
    raise NotImplementedError("Quyền tự viết hàm này")


def decide_after_qc(box_actions: list[BoxAction | None], missed_count: int, image_done: bool) -> Verdict:
    """Kết quả của MỘT ảnh nhỏ sau khi QC xem.

    box_actions: mỗi khung máy báo có một phần tử, None là QC chưa bấm gì cho khung đó.
    missed_count: số khung QC vẽ thêm vì máy bỏ sót.
    image_done: QC đã bấm "Xem xong ảnh này" hay chưa.

    Ví dụ:
      mọi khung đều Báo nhầm, không sót, đã xem xong  ->  ĐẠT
      có ít nhất một khung Đúng lỗi                   ->  LỖI
      không có khung máy, QC vẽ thêm một khung        ->  LỖI
      mọi khung đều Báo nhầm nhưng chưa bấm xem xong  ->  CẦN KIỂM TRA
      còn khung chưa xem, chưa có khung nào đúng lỗi  ->  CẦN KIỂM TRA
    """
    raise NotImplementedError("Quyền tự viết hàm này")
