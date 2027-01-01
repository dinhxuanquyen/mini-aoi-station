"""BÀI TỰ VIẾT 2: IoU, ghép khung, precision và recall.

Chạy test của bài này:  pytest tests/exercises/test_metrics.py
Viết lần lượt từ trên xuống, vì hàm sau dùng lại hàm trước.
"""

from aoi.data.dataset import Box


def iou(a: Box, b: Box) -> float:
    """Độ trùng của hai khung: diện tích phần chung chia cho diện tích phần gộp, từ 0 đến 1.

    Ví dụ: hai khung giống hệt nhau -> 1.0; hai khung rời nhau -> 0.0.
    Khung (0, 0, 10, 10) và (5, 0, 15, 10): phần chung 50, phần gộp 150 -> 0.333...

    Chiều rộng là x2 - x1, không cộng thêm 1.
    Gợi ý: hai khung rời nhau dễ cho ra "chiều rộng âm". Cần xử lý trước khi nhân.
    """
    raise NotImplementedError("Quyền tự viết hàm này")


def count_matches(labels: list[Box], found: list[Box], iou_threshold: float = 0.33) -> tuple[int, int, int]:
    """So khung máy tìm ra với nhãn của MỘT ảnh, trả về (tp, fp, fn).

      tp: khung máy tìm ra khớp với một nhãn
      fp: khung máy tìm ra không khớp nhãn nào (báo nhầm)
      fn: nhãn không được khung nào khớp (bỏ sót)

    Quy tắc:
      - khớp khi IoU LỚN HƠN iou_threshold, đúng bằng thì chưa khớp;
      - mỗi nhãn chỉ ghép với một khung và ngược lại, nên 2 khung cùng trùng 1 nhãn
        cho ra 1 tp và 1 fp;
      - không xét loại lỗi, vì B1 không biết loại.

    Gợi ý: làm sao nhớ được nhãn nào đã có khung ghép rồi?
    """
    raise NotImplementedError("Quyền tự viết hàm này")


def precision_recall(tp: int, fp: int, fn: int) -> tuple[float, float]:
    """Trả về (precision, recall) từ tổng tp, fp, fn của tất cả ảnh.

    Precision: trong các khung máy báo, bao nhiêu phần là đúng.
    Recall: trong các lỗi có thật, máy tìm ra bao nhiêu phần.

    Ví dụ: máy báo 10 khung, 8 khung đúng, còn sót 2 lỗi -> (0.8, 0.8).
    Nếu mẫu số bằng 0 thì trả về 0.0 cho số đó.
    """
    raise NotImplementedError("Quyền tự viết hàm này")
