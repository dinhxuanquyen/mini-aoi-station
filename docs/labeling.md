# Gán nhãn và danh mục lỗi (Bước 2b)

## Bài của Quyền

1. Xem [danh mục lỗi](defects/README.md), viết dấu hiệu và loại dễ nhầm vào `configs/defect_catalog.json`.
   Tải lại trang gán nhãn là thấy.
2. Mở trang gán nhãn, gán 20 ảnh, bấm **Duyệt** từng ảnh. Nhãn gốc được giấu, trang không có chỗ nào xem được.
3. So với nhãn gốc: `python scripts/compare_my_labels.py`. Chỗ khác nhau thì mở lại ảnh và tự hỏi ai đúng.

## Cách dùng trang

| Việc | Thao tác |
|---|---|
| Vẽ khung | chọn loại lỗi rồi kéo chuột trên ảnh kiểm tra |
| Đổi loại | chọn khung rồi bấm phím 1 đến 6 |
| Dời, chỉnh cỡ | kéo khung hoặc kéo bốn góc |
| Xóa, hoàn tác, lưu nháp | `Delete`, `Ctrl+Z`, `Ctrl+S` |

Chuyển sang ảnh khác thì nhãn đang vẽ tự lưu nháp. Sửa ảnh đã duyệt thì nó quay về "Đang làm", phải duyệt lại.

## Xuất nhãn

```powershell
python scripts/export_labels.py --format coco                  # train, val, test của DeepPCB
python scripts/export_labels.py --format coco --labels mine    # nhãn tự vẽ, chỉ ảnh đã duyệt
python scripts/export_labels.py --format yolo --labels mine    # cần viết xong yolo_format.py
python scripts/prepare_yolo.py                                 # nhãn DeepPCB sang YOLO để train
```

| | DeepPCB | COCO |
|---|---|---|
| Khung | hai góc `x1 y1 x2 y2` | góc trên trái, rộng, cao `[x, y, w, h]` |
| Loại lỗi | 1 đến 6 | 1 đến 6 |
| Lưu ở | mỗi ảnh một file | một file JSON cho cả tập |

Xuất xong script đọc ngược file ra và so từng khung với nhãn gốc, lệch thì báo lỗi. Cả 10.013 khung của DeepPCB
xuất sang COCO rồi đọc lại đều khớp: train 5.688, val 1.185, test 3.140. Chia tập theo nhóm bảng mạch, xem `src/aoi/data/split.py`.

## Bên trong

- 20 ảnh lấy ngẫu nhiên từ tập train với seed cố định, không đụng val và test.
- Nhãn lưu ở `data/labeling/<tên ảnh>.json`, không commit. Nhãn DeepPCB gốc không bị sửa.
- `src/aoi/data/labeling.py` kiểm tra và lưu nhãn, `backend/app/api/labeling.py` nối với web,
  `frontend/src/features/labeling/` là giao diện.
