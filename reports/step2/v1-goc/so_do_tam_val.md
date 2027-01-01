# Số đo tạm của B2, model `v1-goc`, 200 ảnh val

Precision và recall theo cách chấm của dự án (IoU > 0,33, hàm trong `metrics.py`): **chưa đo**.

## Bộ đo của Ultralytics 8.4.271

Khớp khi IoU >= 0,5 và đúng loại. Precision, recall lấy ở ngưỡng Ultralytics tự chọn (F1 cao nhất trên val),
nên hơi lạc quan. mAP50 là điểm gộp mọi ngưỡng, từ 0 đến 1.

| Loại | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| tất cả | 0.863 | 0.855 | 0.886 | 0.622 |
| open | 0.621 | 0.854 | 0.760 | 0.481 |
| short | 0.908 | 0.781 | 0.855 | 0.473 |
| mousebite | 0.851 | 0.842 | 0.880 | 0.596 |
| spur | 0.916 | 0.788 | 0.882 | 0.569 |
| copper | 0.951 | 0.964 | 0.982 | 0.846 |
| pin-hole | 0.932 | 0.898 | 0.958 | 0.765 |

## Đếm chạm, B1 cạnh B2

Chạm là giao nhau ít nhất 1 pixel, không xét loại. Dễ hơn IoU nên không phải precision, recall.
Ngưỡng tin cậy của B2 là 0.25, chưa phải ngưỡng Quyền chọn.

Bảng ĐẠT giả lập là ảnh mẫu val được làm lệch và nhiễu nhẹ. Báo một khung trở lên là báo nhầm cả bảng.

| Cách | Nhãn không được chạm | Khung không chạm nhãn nào | Bảng ĐẠT giả lập bị báo | Thời gian trung vị |
|---|---|---|---|---|
| B1 so mẫu (CPU) | 44 / 1185 | 133 / 1380 | 0 / 200 | 7.6 ms |
| B2 YOLO (CPU) | 69 / 1185 | 149 / 1345 | 84 / 200 | 24.4 ms |
