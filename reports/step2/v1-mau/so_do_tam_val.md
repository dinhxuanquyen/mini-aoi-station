# Số đo tạm của B2, model `v1-mau`, 200 ảnh val

Precision và recall theo cách chấm của dự án (IoU > 0,33, hàm trong `metrics.py`): **chưa đo**.

## Bộ đo của Ultralytics 8.4.271

Khớp khi IoU >= 0,5 và đúng loại. Precision, recall lấy ở ngưỡng Ultralytics tự chọn (F1 cao nhất trên val),
nên hơi lạc quan. mAP50 là điểm gộp mọi ngưỡng, từ 0 đến 1.

| Loại | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| tất cả | 0.793 | 0.759 | 0.801 | 0.405 |
| open | 0.678 | 0.759 | 0.693 | 0.338 |
| short | 0.691 | 0.830 | 0.783 | 0.335 |
| mousebite | 0.759 | 0.676 | 0.748 | 0.381 |
| spur | 0.831 | 0.521 | 0.723 | 0.346 |
| copper | 0.922 | 0.907 | 0.961 | 0.568 |
| pin-hole | 0.875 | 0.860 | 0.897 | 0.461 |

## Đếm chạm, B1 cạnh B2

Chạm là giao nhau ít nhất 1 pixel, không xét loại. Dễ hơn IoU nên không phải precision, recall.
Ngưỡng tin cậy của B2 là 0.25, chưa phải ngưỡng Quyền chọn.

Bảng ĐẠT giả lập là ảnh mẫu val được làm lệch và nhiễu nhẹ. Báo một khung trở lên là báo nhầm cả bảng.

| Cách | Nhãn không được chạm | Khung không chạm nhãn nào | Bảng ĐẠT giả lập bị báo | Thời gian trung vị |
|---|---|---|---|---|
| B1 so mẫu (CPU) | 44 / 1185 | 133 / 1380 | 0 / 200 | 7.8 ms |
| B2 YOLO (CPU) | 39 / 1185 | 15 / 1328 | 2 / 200 | 26.8 ms |
