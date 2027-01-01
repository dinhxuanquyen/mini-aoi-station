# Số đo tạm của B2, model `v0-cpu`, 200 ảnh val

Precision và recall theo cách chấm của dự án (IoU > 0,33, hàm trong `metrics.py`): **chưa đo**.

## Bộ đo của Ultralytics 8.4.271

Khớp khi IoU >= 0,5 và đúng loại. Precision, recall lấy ở ngưỡng Ultralytics tự chọn (F1 cao nhất trên val),
nên hơi lạc quan. mAP50 là điểm gộp mọi ngưỡng, từ 0 đến 1.

| Loại | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| tất cả | 0.899 | 0.859 | 0.907 | 0.622 |
| open | 0.751 | 0.826 | 0.844 | 0.522 |
| short | 0.933 | 0.795 | 0.874 | 0.475 |
| mousebite | 0.881 | 0.834 | 0.888 | 0.591 |
| spur | 0.882 | 0.804 | 0.880 | 0.555 |
| copper | 0.979 | 0.976 | 0.985 | 0.837 |
| pin-hole | 0.970 | 0.918 | 0.971 | 0.755 |

## Đếm chạm, B1 cạnh B2

Chạm là giao nhau ít nhất 1 pixel, không xét loại. Dễ hơn IoU nên không phải precision, recall.
Ngưỡng tin cậy của B2 là 0.25, chưa phải ngưỡng Quyền chọn.

Bảng ĐẠT giả lập là ảnh mẫu val được làm lệch và nhiễu nhẹ. Báo một khung trở lên là báo nhầm cả bảng.

| Cách | Nhãn không được chạm | Khung không chạm nhãn nào | Bảng ĐẠT giả lập bị báo lỗi | Thời gian trung vị |
|---|---|---|---|---|
| B1 so mẫu (CPU) | 44 / 1185 | 133 / 1380 | 0 / 200 | 7.8 ms |
| B2 YOLO (CPU) | 56 / 1185 | 114 / 1327 | 76 / 200 | 223.7 ms |
