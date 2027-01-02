# Trạm kiểm tra và màn hình QC

## Chạy

Cần có dữ liệu trước: `python scripts/download_visa.py`, `prepare_visa.py`, rồi `tune_golden.py`.

Cách 1, Docker:

```powershell
docker compose up --build
```

Mở http://localhost:8080. Muốn chạy model YOLO trong Docker thì đặt `$env:INSTALL_TRAIN = "1"` trước khi build, ảnh Docker sẽ nặng hơn vài GB.

Cách 2, hai cửa sổ PowerShell, tiện khi đang sửa code:

```powershell
# Cửa sổ 1, khi .venv đang bật
pip install -e ".[dev]"
uvicorn app.main:create_app --factory --app-dir backend --reload

# Cửa sổ 2
cd frontend
npm install
npm run dev
```

Mở http://localhost:5173. Danh sách API ở http://localhost:8000/docs.

## Một bảng mạch đi qua hệ thống

1. `simulation/board_maker.py` ghép 8 ảnh mạch cùng loại thành một tấm 2 x 4. Ảnh là ảnh chụp thật của VisA, phần lớn là ảnh tốt, xen vài ảnh lỗi.
2. `services/conveyor.py` cấp số seri, áp sự cố đang bật, ghi ảnh ra đĩa.
3. `services/inspection.py` đọc lại ảnh từ đĩa, gọi B1 hoặc B2, lưu khung cùng ngưỡng và tên model.
4. `inspection/decision.py` biến khung thành ĐẠT / LỖI / CẦN KIỂM TRA cho từng ảnh, rồi cho cả bảng.
5. QC xem từng khung. Mỗi lần QC đổi gì, kết quả cả bảng được tính lại.

Tấm ở đây là **tấm giả lập**: VisA chụp từng mạch rời. Tỷ lệ tấm có lỗi 15% là số tự đặt.

## Những điều hệ thống giữ chắc

- Ảnh hỏng, không rõ loại mạch hoặc không căn được không bao giờ được ĐẠT, mà chuyển sang CẦN KIỂM TRA.
- Hàm quyết định bị lỗi thì hiện "Chưa có quyết định", không tự đoán.
- Kết quả của máy không bị sửa khi QC xem. QC đổi ý thì dòng cũ vẫn còn, có ghi giờ hết hiệu lực.
- Đổi ngưỡng chỉ tác động tới bảng vào sau.

## Hàng sản xuất lấy từ đâu

Trạm dùng các ảnh val có `role` là `line` trong `configs/visa_split.csv`. Ảnh máy báo sai ở đây sẽ được đưa vào tập train lần sau,
nên chúng không được dùng để so model cũ với model mới. Tập test không bao giờ chạy qua trạm.

## Chỉnh cấu hình

Số ảnh mỗi bảng, tốc độ băng chuyền, sự cố giả lập: `configs/station.yaml`. Dữ liệu của trạm nằm trong `data/assembly/station/`,
xóa thư mục này là bắt đầu lại từ đầu.
