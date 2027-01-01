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

## Bên trong

- 20 ảnh lấy ngẫu nhiên từ tập train với seed cố định, không đụng val và test.
- Nhãn lưu ở `data/labeling/<tên ảnh>.json`, không commit. Nhãn DeepPCB gốc không bị sửa.
- `src/aoi/data/labeling.py` kiểm tra và lưu nhãn, `backend/app/api/labeling.py` nối với web,
  `frontend/src/features/labeling/` là giao diện.
