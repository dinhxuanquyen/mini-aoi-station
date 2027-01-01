# Phiếu việc

Mỗi phiếu là một chuyện hay gặp ở trạm kiểm tra. Nhà máy và dữ liệu đều là giả lập.
Người nhận phiếu tự tìm nguyên nhân trước, viết báo cáo, rồi mới nhận góp ý.

| Phiếu | Chuyện gì | Cần có trước |
|---|---|---|
| [1](01-ca-dem.md) | Ca đêm nhiều bảng bị báo lỗi | dữ liệu DeepPCB |
| [2](02-tram-3.md) | Trạm ST-03 báo lỗi gần như mọi bảng | dữ liệu DeepPCB |
| [3](03-xem-tay.md) | QC phải xem tay nhiều bảng hơn hẳn | dữ liệu DeepPCB |
| [4](04-hai-canh-bao.md) | Hai cảnh báo trong một ngày | dữ liệu DeepPCB |
| [5](05-loi-moi.md) | Có loại lỗi mới | `yolo_format.py`, `metrics.py`, train được YOLO |
| [6](06-lo-anh-moi.md) | Lô ảnh mới để train thêm | dữ liệu DeepPCB |

## Mở một phiếu

Phiếu 6 không dùng dữ liệu trạm mà tạo riêng một lô ảnh, lệnh nằm trong phiếu. Các phiếu 1 đến 4:

```powershell
python scripts/load_ticket.py 1
$env:AOI_STATION_DIR = "data/tickets/01"
uvicorn app.main:create_app --factory --app-dir backend
```

Cửa sổ thứ hai chạy `npm run dev` trong `frontend/`, rồi mở http://localhost:5173. Nạp mỗi phiếu mất vài phút.
Đừng bấm chạy băng chuyền khi đang mở phiếu, vì bảng mới sẽ trộn vào dữ liệu của phiếu.

Thích dùng SQL thì mở thẳng `data/tickets/01/station.db`. Cột `sim_has_defect` là đáp án của máy giả lập,
nhà máy thật không có cột này, nên đừng dùng nó.

Nguyên nhân nằm trong `configs/tickets.yaml` và `configs/incoming_lot.yaml` ở dạng mã hóa. Giải mã ra thì mất bài tập.

## Mẫu báo cáo

Lưu thành `reports/tickets/phieu-01.md`. Một trang là đủ.

```markdown
# Phiếu 1: <tên>

**Kết luận:** <một câu: cái gì hỏng, ở đâu, từ lúc nào>

**Bằng chứng**
- <số đếm, kèm tổng: 12/60 chứ không chỉ 20%>
- <số seri của 3 bảng tiêu biểu>

**Đã loại trừ**
- <nguyên nhân khác đã nghĩ tới, và vì sao không phải>

**Ảnh hưởng:** <bao nhiêu bảng phải kiểm lại, có lỗi nào có thể đã lọt không>

**Đề nghị:** <việc làm ngay, việc làm sau để không lặp lại>

**Chưa chắc:** <điều cần hỏi thêm hoặc đo thêm>
```
