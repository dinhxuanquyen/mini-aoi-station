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
pip install -e ".[dev]"
python scripts/download_data.py   # tải DeepPCB về data/
python scripts/check_dataset.py   # đếm ảnh, kiểm tra nhãn
python scripts/show_samples.py    # vẽ ảnh mẫu vào reports/step1/
pytest                            # chạy kiểm thử
```

## 6 loại lỗi (缺陷类型)

| DeepPCB | Tiếng Việt | 中文 |
|---|---|---|
| open | đứt mạch | 开路 |
| short | chập mạch | 短路 |
| mousebite | chuột cắn | 鼠咬 |
| spur | gai đồng | 毛刺 |
| copper | đồng thừa | 残铜 |
| pin-hole | lỗ kim | 针孔 |

Phiên âm, mô tả và nguồn tra cứu: [docs/defect-glossary.md](docs/defect-glossary.md).

## Cấu trúc

```
src/aoi/      thư viện chính: data/ (dữ liệu), inspection/ (kiểm tra)
scripts/      lệnh chạy từ terminal
tests/        kiểm thử
docs/         tài liệu
reports/      kết quả đã xuất
data/         dữ liệu tải về, không đưa lên GitHub
```

Chi tiết: [docs/architecture.md](docs/architecture.md). Quy ước nhánh và commit: [CONTRIBUTING.md](CONTRIBUTING.md).

## Dữ liệu

[DeepPCB](https://github.com/tangsanli5201/DeepPCB): 1.500 cặp ảnh 640x640, 10.013 khung lỗi, 6 loại.
File LICENSE của bộ dữ liệu ghi MIT, nhưng README của họ ghi chỉ dùng cho mục đích nghiên cứu.
Ảnh trong `reports/step1/` được vẽ từ bộ dữ liệu này.
