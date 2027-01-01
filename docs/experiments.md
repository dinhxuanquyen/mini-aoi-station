# Năm lần train YOLO và điều rút ra (Bước 3)

> Nếu bạn đang làm bài "xếp 20 ảnh sai" trong [error-analysis.md](error-analysis.md), hãy điền phiếu xong rồi mới đọc trang này.

Đo ngày 01/01/2027 trên 200 ảnh val, bằng `scripts/eval_b2_provisional.py`. Mọi bản train 30 epoch trên CPU, trừ `v0-cpu`.
mAP50 do Ultralytics tính. Ba cột đếm dùng luật chạm (giao nhau ít nhất 1 pixel) ở ngưỡng tin cậy 0,25.
Precision và recall theo cách chấm của dự án: **chưa đo**.
Cột cuối đã đo lại sau khi sửa bộ giả lập, xem [improvement.md](improvement.md).

| Bản | Khác nhau ở đâu | mAP50 | mAP50-95 | Nhãn bị sót | Khung thừa | Bảng ĐẠT giả lập bị báo |
|---|---|---|---|---|---|---|
| `v0-cpu` | bản đầu, dừng sớm ở epoch 36 | 0,907 | 0,622 | 56 / 1185 | 114 / 1327 | 92 / 200 |
| `v1-goc` | bản gốc, chạy đủ lịch | 0,886 | 0,622 | 69 / 1185 | 149 / 1345 | 89 / 200 |
| `v1-sach` | thêm 200 ảnh mẫu không lỗi vào train | 0,913 | 0,630 | 59 / 1185 | 158 / 1362 | 67 / 200 |
| `v1-mau` | YOLO xem thêm ảnh mẫu, có viền xám khi train | 0,801 | 0,405 | 39 / 1185 | 15 / 1328 | 1 / 200 |
| `v2-goc` | bản gốc, bỏ ghép, thu phóng, dời và đổi màu ảnh | 0,882 | 0,686 | 50 / 1185 | 146 / 1371 | 100 / 200 |
| `v2-mau` | YOLO xem thêm ảnh mẫu, biến đổi ảnh như `v2-goc` | 0,953 | 0,744 | 13 / 1185 | 10 / 1256 | 0 / 200 |
| B1 | so mẫu bằng OpenCV, không train | không có | không có | 44 / 1185 | 133 / 1380 | 0 / 200 |

## Đọc kết quả

- **Cái giúp nhiều nhất là cho YOLO xem ảnh mẫu.** `v2-goc` và `v2-mau` giống hệt nhau trừ đầu vào. Khung thừa giảm từ 146
  xuống 10, nhãn bị sót giảm từ 50 xuống 13. Model gốc chỉ thấy ảnh kiểm tra, nên không thể biết một khe trắng mảnh là
  lỗi đứt mạch hay là thiết kế của bảng.
- **Thêm ảnh sạch giúp ít.** Bảng ĐẠT bị báo giảm từ 89 xuống 67, khung thừa không giảm. Hai bản cùng dữ liệu gốc
  (`v0-cpu` và `v1-goc`) đã lệch nhau 92 với 89, nên mức giảm này lớn hơn độ lệch giữa hai lần train, nhưng mới thử một lần.
- **Bỏ ghép ảnh không phải lý do.** `v2-goc` có khung sát hơn (mAP50-95) nhưng không bớt báo nhầm.

## Hai lỗi cấu hình đã gặp

1. **Dừng sớm quá sớm.** `patience: 20` dừng `v0-cpu` ở epoch 36, trước 10 epoch cuối mà Ultralytics tắt ghép ảnh.
   Giờ đặt `patience: 0`.
2. **Viền xám.** Ghép, thu nhỏ, dời ảnh chèn màu xám 114 quanh ảnh. Ở kênh "chỗ khác nhau", xám nghĩa là khác mẫu, trong khi
   lúc chạy thật kênh này gần như toàn số 0. `v1-mau` vì vậy tìm đúng chỗ nhưng vẽ khung hẹp: đo giữa chừng, khung rộng
   khoảng 0,8 lần nhãn, kể cả trên ảnh train. Lỗi này không báo gì, chỉ lộ ra khi so bề rộng khung.

## Chưa chắc

- Mỗi bản chỉ train một lần, một seed.
- Epoch tốt nhất và hướng thử đều chọn bằng chính tập val này, nên các số hơi lạc quan. Tập test chưa đụng tới.
- Bảng ĐẠT giả lập làm từ chính ảnh mẫu, nên B1 và các bản `mau` có lợi thế. Bảng ĐẠT chụp thật có thể cho kết quả xấu hơn.
- `v2-mau` mất một ưu điểm của YOLO: giờ nó cần ảnh mẫu đúng loại bảng và căn trùng, giống B1.
- Các bản này train bằng hàm đổi nhãn tạm nằm ngoài repo, đã kiểm tra khớp cả 6.873 khung nhãn gốc của train và val.

## Chạy lại

```powershell
python scripts/prepare_yolo.py --with-template
python scripts/train_yolo.py --name v3-mau --data data/yolo_template/data.yaml --config configs/train_yolo_template.yaml
python scripts/eval_b2_provisional.py --name v3-mau
```
