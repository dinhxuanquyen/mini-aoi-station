# Mini AOI Factory

Phần mềm học tập mô phỏng trạm kiểm tra lỗi bảng mạch bằng ảnh
(AOI: Automated Optical Inspection, kiểm tra quang học tự động).
Nhà máy trong dự án là giả định.

## Trạng thái

Đang ở Bước 1 (dữ liệu và so ảnh với mẫu chuẩn).

| Phần | Trạng thái |
|---|---|
| Kiểm tra bộ dữ liệu DeepPCB | Xong |
| 12 ảnh mẫu có khung lỗi, đủ 6 loại | Xong |
| B1: so ảnh với mẫu bằng OpenCV | Bản nháp, còn báo thừa nhiều, chưa chốt cấu hình |
| Số đo B1 trên 50 ảnh, precision, recall | Chưa đo |
| Đổi nhãn sang YOLO | Chưa làm |

## Chạy thử (Windows PowerShell)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/download_data.py   # tải DeepPCB về data/
python scripts/check_dataset.py   # đếm ảnh, kiểm tra nhãn
python scripts/show_samples.py    # vẽ ảnh mẫu vào reports/step1/
```

## Cấu trúc

```
src/aoi/    dataset.py (đọc dữ liệu), template_compare.py (B1, bản nháp)
scripts/    các lệnh chạy
reports/    kết quả đã xuất
tests/      kiểm thử (chưa có)
data/       dữ liệu tải về, không đưa lên GitHub
```

## Dữ liệu

[DeepPCB](https://github.com/tangsanli5201/DeepPCB): 1.500 cặp ảnh 640x640, 10.013 khung lỗi, 6 loại.
File LICENSE của bộ dữ liệu ghi MIT, nhưng README của họ ghi chỉ dùng cho mục đích nghiên cứu.
Ảnh trong `reports/step1/` được vẽ từ bộ dữ liệu này.
