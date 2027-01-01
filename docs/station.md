# Trạm kiểm tra và màn hình QC

## Chạy

Cần có dữ liệu trước: `python scripts/download_data.py`.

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

1. `simulation/board_maker.py` ghép 24 ảnh nhỏ thành một bảng. Phần lớn là ảnh mẫu đã làm lệch và nhiễu nhẹ, xen vài ảnh có lỗi của DeepPCB.
2. `services/conveyor.py` cấp số seri, áp sự cố đang bật, ghi ảnh ra đĩa.
3. `services/inspection.py` đọc lại ảnh từ đĩa, gọi B1 hoặc B2, lưu khung cùng ngưỡng và tên model.
4. `inspection/decision.py` (bài tự viết) biến khung thành ĐẠT / LỖI / CẦN KIỂM TRA cho từng ảnh, rồi cho cả bảng.
5. QC xem từng khung. Mỗi lần QC đổi gì, kết quả cả bảng được tính lại.

Bảng ở đây là **bảng giả lập**: DeepPCB không cho biết ảnh nào thuộc cùng một tấm. Tỷ lệ bảng lỗi 15% là số tự đặt.

## Những điều hệ thống giữ chắc

- Ảnh hỏng, thiếu ảnh mẫu hoặc sai kích thước không bao giờ được ĐẠT, mà chuyển sang CẦN KIỂM TRA.
- Hàm quyết định còn trống hoặc bị lỗi thì hiện "Chưa có quyết định", không tự đoán.
- Kết quả của máy không bị sửa khi QC xem. QC đổi ý thì dòng cũ vẫn còn, có ghi giờ hết hiệu lực.
- Đổi ngưỡng chỉ tác động tới bảng vào sau.

## Hàng sản xuất lấy từ đâu

Trạm dùng ảnh nhóm `group77000` trong tập val. Ảnh máy báo sai ở đây sẽ được đưa vào tập train lần sau,
nên nhóm này không được dùng để so model cũ với model mới. Tập test không bao giờ chạy qua trạm.

## Chỉnh cấu hình

Số ảnh mỗi bảng, tốc độ băng chuyền, sự cố giả lập: `configs/station.yaml`. Dữ liệu của trạm nằm trong `data/station/`,
xóa thư mục này là bắt đầu lại từ đầu.
