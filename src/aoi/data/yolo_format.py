"""BÀI TỰ VIẾT 1: đổi nhãn DeepPCB sang định dạng YOLO.

Chạy test của bài này:  pytest tests/exercises/test_yolo_format.py
"""


def label_line_to_yolo(line: str, image_width: int, image_height: int) -> str:
    """Đổi một dòng nhãn DeepPCB thành một dòng nhãn YOLO.

    Đầu vào: dòng "x1 y1 x2 y2 loại", tọa độ tính bằng pixel, loại từ 1 đến 6.
    Đầu ra:  dòng "loại x_tâm y_tâm rộng cao", trong đó:
      - loại bắt đầu từ 0, vì YOLO đánh số lớp từ 0;
      - bốn số còn lại là tỷ lệ so với kích thước ảnh, nằm trong khoảng 0 đến 1;
      - mỗi tỷ lệ viết đúng 6 chữ số sau dấu chấm, các số cách nhau một dấu cách.

    Ví dụ với ảnh rộng 640, cao 640:
      "0 0 640 640 1"      ->  "0 0.500000 0.500000 1.000000 1.000000"
      "160 320 480 640 3"  ->  "2 0.500000 0.750000 0.500000 0.500000"

    Dòng nhãn sai (thiếu số, loại lạ, khung ngược) thì báo ValueError.

    Gợi ý: trong aoi.data.dataset đã có một hàm đọc và kiểm tra dòng nhãn.
    Hãy vẽ một khung ra giấy, ghi x1, x2 và tâm, trước khi viết.
    """
    raise NotImplementedError("Quyền tự viết hàm này")
