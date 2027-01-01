# Mini AOI Factory

Phần mềm học tập mô phỏng trạm kiểm tra lỗi bảng mạch bằng ảnh
(AOI: Automated Optical Inspection, kiểm tra quang học tự động).
Nhà máy trong dự án là giả định.

## Trạng thái

Trạm kiểm tra giả lập soi bảng mạch trần, trước khi gắn linh kiện. Trạm, màn hình QC, thống kê, vòng cải tiến, công cụ dữ liệu và trợ lý đã chạy được. Model YOLO đầu tiên đã train, còn chờ hai hàm tự viết để chấm theo cách của dự án.

| Phần | Trạng thái |
|---|---|
| Kiểm tra bộ dữ liệu DeepPCB | Xong |
| 12 ảnh mẫu có khung lỗi, đủ 6 loại | Xong |
| B1: so ảnh với mẫu bằng OpenCV | Xong, cấu hình chọn trên ảnh train |
| Số đo thô của B1 trên 50 ảnh val | Xong, xem bên dưới |
| Đổi nhãn sang YOLO, precision, recall | Có đề bài và test, chưa viết |
| B2: train YOLO26 nano | Xong 6 bản, tốt nhất là `v2-mau`, số đo tạm bên dưới |
| Chọn ngưỡng, bảng so B1 với B2 | Script đã sẵn, chờ `metrics.py` |
| Gán nhãn 20 ảnh tập và danh mục lỗi | Trang đã sẵn, chưa gán, chưa viết mô tả |
| Phiếu 20 ảnh YOLO làm sai | Đã lọc và vẽ, chưa xếp nguyên nhân |
| Trạm kiểm tra: băng chuyền giả lập, số seri, khung lỗi, chỉnh ngưỡng, sự cố giả lập | Xong |
| Màn hình QC: Đúng lỗi, Báo nhầm, Bỏ sót, ghi chú | Xong |
| Thống kê theo giờ, cảnh báo khi tỷ lệ lỗi tăng khác thường, báo cáo tuần | Xong |
| Vòng cải tiến: gom ảnh máy làm sai, so model, đổi model, quay về bản cũ | Xong phần mềm, chưa train lại model nào |
| 6 phiếu việc tập tìm nguyên nhân sự cố | Có dữ liệu và đề bài, chưa làm |
| Tìm ảnh hỏng, mờ, tối, trùng; ảnh lọt từ tập chấm điểm vào train | Xong, đo trên ảnh hỏng giả lập |
| Xuất COCO, đọc lại khớp cả 10.013 khung | Xong |
| Xuất YOLO | Script đã sẵn, chờ hàm đổi nhãn |
| Trợ lý hỏi đáp: tìm trong sổ tay giả lập, dẫn nguồn, nói không biết | Xong, có số đo bên dưới |
| Câu trả lời do LLM nội bộ viết (Qwen3.5 4B qua Ollama) | Xong, có số đo bên dưới, chưa chạy trên card đồ họa |
| Câu trả lời do dịch vụ LLM bên ngoài viết | Code đã sẵn, chưa chạy thật vì chưa có khóa API |
| Quy tắc ĐẠT / LỖI / CẦN KIỂM TRA | Có đề bài và test, chưa viết; trạm hiện "Chưa có quyết định" |

![Màn hình trạm](docs/images/tram.png)

![Màn hình QC](docs/images/qc.png)

![Màn hình thống kê](docs/images/thong-ke.png)

![Màn hình dữ liệu](docs/images/du-lieu.png)

![Màn hình trợ lý](docs/images/tro-ly.png)

## Kết quả B1

Đo trên 50 cặp ảnh val, gồm các nhóm bảng mạch không dùng để dò cấu hình. Tập test chưa đụng tới.

| Số đo | Kết quả |
|---|---|
| Khung nhãn không được khung B1 nào chạm vào | 6 / 284 |
| Khung B1 không chạm khung nhãn nào | 48 / 348 |
| Ảnh có ít nhất một khung thừa | 10 / 50 |
| Bảng ĐẠT giả lập bị báo lỗi | 0 / 50 |
| Thời gian mỗi cặp ảnh (trung vị, chỉ CPU) | 11,1 ms |
| Precision, recall | chưa đo |

"Chạm" là giao nhau ít nhất 1 pixel, dễ hơn nhiều so với cách chấm bằng IoU, nên không dùng thay precision/recall.
Bảng ĐẠT là ảnh mẫu được làm lệch và nhiễu nhẹ bằng máy tính. Con số 0 / 50 không nói lên tỷ lệ báo nhầm trong thực tế.

Điểm yếu đã biết: B1 chỉ dịch cả ảnh mẫu theo một hướng. Khi ảnh méo nhẹ, nửa trái và nửa phải lệch khác nhau
thì mép đường mạch bị báo nhầm. 45 trong 48 khung thừa nằm ở nhóm `group50600`. Xem `reports/step1/b1_4_anh_kho.png`.

## Kết quả tạm của B2

Đo trên 200 ảnh val, chưa đụng tập test. Ba dòng cuối dùng luật chạm như bảng B1 ở trên, ngưỡng tin cậy 0,25.

| Số đo | B1 so mẫu | YOLO chỉ xem ảnh kiểm tra (`v2-goc`) | YOLO xem thêm ảnh mẫu (`v2-mau`) |
|---|---|---|---|
| mAP50 (bộ đo của Ultralytics) | không có | 0,882 | 0,953 |
| Nhãn không được khung nào chạm | 44 / 1185 | 50 / 1185 | 13 / 1185 |
| Khung không chạm nhãn nào | 133 / 1380 | 146 / 1371 | 10 / 1256 |
| Bảng ĐẠT giả lập bị báo lỗi | 0 / 200 | 99 / 200 | 0 / 200 |

Precision, recall theo cách chấm của dự án: chưa đo. Epoch tốt nhất chọn trên chính tập val này nên các số hơi lạc quan.
Mỗi bản mới train một lần, với nhãn đổi bằng một hàm tạm nằm ngoài repo. Cách thử và các giới hạn:
[docs/experiments.md](docs/experiments.md).

## Kết quả trợ lý hỏi đáp

Chấm bằng 28 câu để riêng, không dùng khi chỉnh máy.

| Số đo | Chỉ tìm trong sổ tay | Có LLM nội bộ Qwen3.5 4B |
|---|---|---|
| Câu có trong sổ tay: dẫn đúng mục | 15 / 17 | 14 / 17 |
| Câu bẫy không có trong sổ tay: nói không biết | 8 / 11 | 11 / 11 |

Trong 28 câu LLM viết trên cả hai bộ câu hỏi, 2 câu sai nghĩa, một câu nói ngược sổ tay. Màn hình luôn hiện đoạn gốc để đối chiếu.

Câu hỏi và sổ tay do cùng một người soạn, nên điểm thật có thể thấp hơn. Các câu sai: [docs/assistant.md](docs/assistant.md).

## Chạy thử (Windows PowerShell)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/download_data.py   # tải DeepPCB về data/
python scripts/check_dataset.py   # đếm ảnh, kiểm tra nhãn
python scripts/show_samples.py    # vẽ ảnh mẫu vào reports/step1/
python scripts/tune_b1.py         # dò cấu hình B1 trên 100 ảnh train
python scripts/run_b1.py          # đo B1 trên 50 ảnh val
pytest                            # chạy kiểm thử
pytest tests/exercises            # chấm bài tự viết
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
src/aoi/      thư viện chính: đọc dữ liệu, kiểm tra, đo, giả lập
backend/      máy chủ FastAPI và SQLite
frontend/     giao diện React, tiếng Việt kèm tiếng Trung
scripts/      lệnh chạy từ terminal
tests/        kiểm thử
docs/         tài liệu
configs/      cấu hình train và trạm kiểm tra
reports/      kết quả đã xuất
data/         dữ liệu tải về, không đưa lên GitHub
```

Chạy trạm kiểm tra: [docs/station.md](docs/station.md). Thống kê và vòng cải tiến: [docs/improvement.md](docs/improvement.md).
Kiểm tra chất lượng ảnh: [docs/data-quality.md](docs/data-quality.md). Gán nhãn và xuất COCO, YOLO: [docs/labeling.md](docs/labeling.md).
Trợ lý hỏi đáp và cách bật LLM: [docs/assistant.md](docs/assistant.md).
Phiếu việc: [docs/tickets](docs/tickets/README.md). Train YOLO: [docs/training.md](docs/training.md).

## Dữ liệu

[DeepPCB](https://github.com/tangsanli5201/DeepPCB): 1.500 cặp ảnh 640x640, 10.013 khung lỗi, 6 loại.
File LICENSE của bộ dữ liệu ghi MIT, nhưng README của họ ghi chỉ dùng cho mục đích nghiên cứu.
Ảnh trong `reports/step1/` được vẽ từ bộ dữ liệu này.

Chia dữ liệu: 800 ảnh train, 200 ảnh val, 500 ảnh test để chấm lần cuối. Train và val không chung nhóm bảng mạch,
để điểm val không cao giả. Tập test theo cách chia gốc của DeepPCB.
