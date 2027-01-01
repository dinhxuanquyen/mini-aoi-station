# Số đo tạm của B2, model `v1-sach`, 200 ảnh val

Precision và recall theo cách chấm của dự án (IoU > 0,33, hàm trong `metrics.py`): **chưa đo**.

## Bộ đo của Ultralytics 8.4.271

Khớp khi IoU >= 0,5 và đúng loại. Precision, recall lấy ở ngưỡng Ultralytics tự chọn (F1 cao nhất trên val),
nên hơi lạc quan. mAP50 là điểm gộp mọi ngưỡng, từ 0 đến 1.

| Loại | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| tất cả | 0.912 | 0.838 | 0.913 | 0.630 |
| open | 0.725 | 0.853 | 0.856 | 0.556 |
| short | 0.929 | 0.746 | 0.863 | 0.474 |
| mousebite | 0.884 | 0.824 | 0.902 | 0.598 |
| spur | 0.971 | 0.742 | 0.898 | 0.561 |
| copper | 0.982 | 0.962 | 0.985 | 0.822 |
| pin-hole | 0.980 | 0.902 | 0.971 | 0.771 |

## Đếm chạm, B1 cạnh B2

Chạm là giao nhau ít nhất 1 pixel, không xét loại. Dễ hơn IoU nên không phải precision, recall.
Ngưỡng tin cậy của B2 là 0.25, chưa phải ngưỡng Quyền chọn.

Bảng ĐẠT giả lập là ảnh mẫu val được làm lệch và nhiễu nhẹ. Báo một khung trở lên là báo nhầm cả bảng.

| Cách | Nhãn không được chạm | Khung không chạm nhãn nào | Bảng ĐẠT giả lập bị báo | Thời gian trung vị |
|---|---|---|---|---|
| B1 so mẫu (CPU) | 44 / 1185 | 133 / 1380 | 0 / 200 | 7.8 ms |
| B2 YOLO (CPU) | 59 / 1185 | 158 / 1362 | 63 / 200 | 25.0 ms |
