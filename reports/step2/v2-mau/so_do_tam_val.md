# Số đo tạm của B2, model `v2-mau`, 200 ảnh val

Precision và recall theo cách chấm của dự án (IoU > 0,33, hàm trong `metrics.py`): **chưa đo**.

## Bộ đo của Ultralytics 8.4.271

Khớp khi IoU >= 0,5 và đúng loại. Precision, recall lấy ở ngưỡng Ultralytics tự chọn (F1 cao nhất trên val),
nên hơi lạc quan. mAP50 là điểm gộp mọi ngưỡng, từ 0 đến 1.

| Loại | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| tất cả | 0.924 | 0.925 | 0.953 | 0.744 |
| open | 0.913 | 0.911 | 0.941 | 0.632 |
| short | 0.927 | 0.881 | 0.901 | 0.541 |
| mousebite | 0.889 | 0.940 | 0.952 | 0.721 |
| spur | 0.857 | 0.911 | 0.945 | 0.709 |
| copper | 0.986 | 0.964 | 0.994 | 0.944 |
| pin-hole | 0.971 | 0.943 | 0.982 | 0.919 |

## Đếm chạm, B1 cạnh B2

Chạm là giao nhau ít nhất 1 pixel, không xét loại. Dễ hơn IoU nên không phải precision, recall.
Ngưỡng tin cậy của B2 là 0.25, chưa phải ngưỡng Quyền chọn.

Bảng ĐẠT giả lập là ảnh mẫu val được làm lệch và nhiễu nhẹ. Báo một khung trở lên là báo nhầm cả bảng.

| Cách | Nhãn không được chạm | Khung không chạm nhãn nào | Bảng ĐẠT giả lập bị báo | Thời gian trung vị |
|---|---|---|---|---|
| B1 so mẫu (CPU) | 44 / 1185 | 133 / 1380 | 0 / 200 | 7.3 ms |
| B2 YOLO (CPU) | 13 / 1185 | 10 / 1256 | 0 / 200 | 27.0 ms |
