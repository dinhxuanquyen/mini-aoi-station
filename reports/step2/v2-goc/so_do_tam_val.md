# Số đo tạm của B2, model `v2-goc`, 200 ảnh val

Precision và recall theo cách chấm của dự án (IoU > 0,33, hàm trong `metrics.py`): **chưa đo**.

## Bộ đo của Ultralytics 8.4.271

Khớp khi IoU >= 0,5 và đúng loại. Precision, recall lấy ở ngưỡng Ultralytics tự chọn (F1 cao nhất trên val),
nên hơi lạc quan. mAP50 là điểm gộp mọi ngưỡng, từ 0 đến 1.

| Loại | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| tất cả | 0.876 | 0.832 | 0.882 | 0.686 |
| open | 0.740 | 0.824 | 0.830 | 0.551 |
| short | 0.869 | 0.750 | 0.820 | 0.484 |
| mousebite | 0.819 | 0.811 | 0.844 | 0.635 |
| spur | 0.936 | 0.732 | 0.859 | 0.640 |
| copper | 0.951 | 0.947 | 0.975 | 0.918 |
| pin-hole | 0.943 | 0.926 | 0.964 | 0.886 |

## Đếm chạm, B1 cạnh B2

Chạm là giao nhau ít nhất 1 pixel, không xét loại. Dễ hơn IoU nên không phải precision, recall.
Ngưỡng tin cậy của B2 là 0.25, chưa phải ngưỡng Quyền chọn.

Bảng ĐẠT giả lập là ảnh mẫu val được làm lệch và nhiễu nhẹ. Báo một khung trở lên là báo nhầm cả bảng.

| Cách | Nhãn không được chạm | Khung không chạm nhãn nào | Bảng ĐẠT giả lập bị báo | Thời gian trung vị |
|---|---|---|---|---|
| B1 so mẫu (CPU) | 44 / 1185 | 133 / 1380 | 0 / 200 | 7.7 ms |
| B2 YOLO (CPU) | 50 / 1185 | 146 / 1371 | 100 / 200 | 25.5 ms |
