# Gán nhãn và danh mục lỗi

Trang gán nhãn có sẵn 20 ảnh lỗi để tập. Nhãn gốc được giấu, trang không có chỗ nào xem được.

1. Đọc [danh mục lỗi](defects/README.md): dấu hiệu nhận ra và loại dễ nhầm.
2. Gán 20 ảnh, bấm **Duyệt** từng ảnh.
3. So với nhãn gốc: `python scripts/compare_my_labels.py`. Chỗ khác nhau thì mở lại ảnh và tự hỏi ai đúng.

Chưa có ai gán đủ 20 ảnh, nên chưa có số về độ khớp giữa hai người gán.

## Cách dùng trang

| Việc | Thao tác |
|---|---|
| Vẽ khung | chọn loại lỗi rồi kéo chuột trên ảnh chụp |
| Đổi loại | chọn khung rồi bấm phím 1 đến 6 |
| Dời, chỉnh cỡ | kéo khung hoặc kéo bốn góc |
| Xóa, hoàn tác, lưu nháp | `Delete`, `Ctrl+Z`, `Ctrl+S` |

Chuyển sang ảnh khác thì nhãn đang vẽ tự lưu nháp. Sửa ảnh đã duyệt thì nó quay về "Đang làm", phải duyệt lại.

## Xuất nhãn

```powershell
python scripts/export_labels.py --format coco                  # train, val, test của VisA
python scripts/export_labels.py --format coco --labels mine    # nhãn tự vẽ, chỉ ảnh đã duyệt
python scripts/export_labels.py --format yolo --labels mine
python scripts/prepare_yolo.py                                 # nhãn VisA sang YOLO để train
```

| | File nhãn của dự án | COCO |
|---|---|---|
| Khung | hai góc `x1 y1 x2 y2` | góc trên trái, rộng, cao `[x, y, w, h]` |
| Loại lỗi | 1 đến 6 | 1 đến 6 |
| Lưu ở | mỗi ảnh một file | một file JSON cho cả tập |

Xuất xong script đọc ngược file ra và so từng khung với nhãn gốc, lệch thì báo lỗi.

## Bên trong

- 20 ảnh lấy ngẫu nhiên từ ảnh lỗi của tập train với seed cố định, không đụng val và test.
- Nhãn lưu ở `data/assembly/labeling/<tên ảnh>.json`, không commit. Nhãn gốc của VisA không bị sửa.
- `src/aoi/data/labeling.py` kiểm tra và lưu nhãn, `backend/app/api/labeling.py` nối với web,
  `frontend/src/features/labeling/` là giao diện.
