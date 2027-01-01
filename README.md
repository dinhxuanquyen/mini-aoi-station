# Mini AOI Factory

Phần mềm học tập mô phỏng trạm kiểm tra lỗi bảng mạch trần bằng ảnh, trước khi gắn linh kiện
(AOI: Automated Optical Inspection, kiểm tra quang học tự động). Nhà máy, số seri và sổ tay quy trình đều là giả định.

*A learning project that simulates an optical inspection station for bare circuit boards. It compares template matching
(OpenCV) with a YOLO nano model on the public DeepPCB dataset, lets an operator confirm or reject each finding,
and feeds the mistakes back into training. Results below are provisional.*

![Trạm kiểm tra: bản đồ bảng 24 ảnh, khung lỗi kèm loại và độ tin cậy](docs/images/tram.png)

## Làm được gì

```mermaid
flowchart LR
    A[Băng chuyền giả lập<br>24 ảnh mỗi bảng] --> B{Kiểm tra}
    B --> B1[B1: so ảnh mẫu<br>OpenCV]
    B --> B2[B2: YOLO26 nano]
    B1 --> C[Khung nghi lỗi]
    B2 --> C
    C --> D[ĐẠT / LỖI / CẦN KIỂM TRA]
    D --> E[QC xác nhận]
    E --> F[Thống kê, cảnh báo]
    E --> G[Ảnh máy làm sai]
    G --> H[Train lại, so model,<br>đổi hoặc quay về bản cũ]
    H -.-> B
```

| Trang | Dùng để |
|---|---|
| Trạm kiểm tra | chạy băng chuyền, xem khung lỗi, chỉnh ngưỡng, bật sự cố giả lập |
| QC xác nhận | bấm Đúng lỗi, Báo nhầm, vẽ khung Bỏ sót, ghi chú |
| Thống kê | tỷ lệ lỗi theo giờ, theo loại, cảnh báo khi tăng khác thường, báo cáo tuần |
| Model | so các model trên cùng bộ ảnh, đổi model kèm lý do, quay về bản trước |
| Gán nhãn | vẽ và sửa khung, chọn loại lỗi, duyệt nhãn |
| Dữ liệu | tìm ảnh hỏng, mờ, tối, trùng; xuất nhãn COCO |
| Trợ lý | hỏi sổ tay xử lý lỗi, luôn dẫn nguồn, không có thì nói không biết |

Công nghệ: Python, OpenCV, Ultralytics, FastAPI, SQLite, React, Vite, pytest, Docker Compose. Giao diện tiếng Việt kèm tiếng Trung.

## Kết quả tạm: so mẫu và YOLO

Đo ngày 01/01/2027 trên 200 ảnh val, chạy bằng CPU, ngưỡng tin cậy của YOLO là 0,25. Tập test chưa đụng tới.

| Số đo | B1 so mẫu | YOLO chỉ xem ảnh kiểm tra (`v2-goc`) | YOLO xem thêm ảnh mẫu (`v2-mau`) |
|---|---|---|---|
| Precision, recall theo cách chấm của dự án | chưa đo | chưa đo | chưa đo |
| mAP50 (bộ đo của Ultralytics) | không có | 0,882 | 0,953 |
| Nhãn không được khung nào chạm | 44 / 1185 | 50 / 1185 | 13 / 1185 |
| Khung không chạm nhãn nào | 133 / 1380 | 146 / 1371 | 10 / 1256 |
| Ảnh ĐẠT giả lập bị báo lỗi | 0 / 200 | 100 / 200 | 0 / 200 |
| Thời gian mỗi ảnh, trung vị | 7,3 ms | 25,5 ms | 27,0 ms |

Đọc bảng này cần nhớ:

- "Chạm" là giao nhau ít nhất 1 pixel, dễ hơn nhiều so với chấm bằng IoU, nên không thay được precision và recall.
- Epoch tốt nhất của YOLO được chọn trên chính tập val này, nên số của YOLO hơi lạc quan. Mỗi bản mới train một lần.
- Ảnh ĐẠT là ảnh mẫu được làm lệch và nhiễu nhẹ bằng máy tính, nên B1 và `v2-mau` có lợi thế. Không suy ra tỷ lệ báo nhầm ngoài thực tế.
- B1 và `v2-mau` cần ảnh mẫu đúng loại bảng. `v2-goc` thì không.
- B1 chỉ dịch cả ảnh mẫu theo một hướng, nên ảnh méo nhẹ làm mép đường mạch bị báo nhầm. Ví dụ: [b1_4_anh_kho.png](reports/step1/b1_4_anh_kho.png).

Một bảng có 24 ảnh, nên báo nhầm hiếm ở từng ảnh vẫn có thể chặn cả bảng tốt. Đo theo cả bảng, 240 bảng tốt và 60 bảng lỗi giả lập:

| Cách kiểm tra | Bảng tốt bị báo lỗi | Bảng lỗi bắt được |
|---|---|---|
| B1 | 0 / 240 | 60 / 60 |
| `v2-mau`, ngưỡng 0,25 | 2 / 240 | 60 / 60 |
| `v2-mau`, ngưỡng 0,40 | 0 / 240 | 60 / 60 |

Cột cuối là bài dễ: mỗi ảnh lỗi của DeepPCB có khoảng 7 lỗi, chỉ cần thấy một. Số bảng tốt bị báo cũng chưa đủ nhiều để nói cách nào báo nhầm ít hơn.
Trạm vẫn mặc định dùng B1. Cách đo, kết quả khi đèn yếu, ảnh lệch, ảnh nhiễu: [docs/improvement.md](docs/improvement.md).

Số gốc của từng lần đo nằm trong `reports/step2/<tên model>/`. Cấu hình B1 được chọn trên 100 ảnh train, xem `reports/step1/`.
Phân tích cả 6 lần train: [docs/experiments.md](docs/experiments.md) (có lời giải bài xếp 20 ảnh sai, nên làm bài xong rồi hãy đọc).

![So hai cách kiểm tra trên trang Model, 100 ảnh val không chạy qua trạm](docs/images/model.png)

## Kết quả trợ lý hỏi đáp

Chấm bằng 28 câu để riêng, không dùng khi chỉnh máy.

| Số đo | Chỉ tìm trong sổ tay | Có LLM nội bộ Qwen3.5 4B |
|---|---|---|
| Câu có trong sổ tay: dẫn đúng mục | 15 / 17 | 14 / 17 |
| Câu bẫy không có trong sổ tay: nói không biết | 8 / 11 | 11 / 11 |

Đọc lại 28 câu LLM đã viết trên cả hai bộ câu hỏi thì có 2 câu sai nghĩa, một câu nói ngược sổ tay. Vì vậy màn hình luôn hiện đoạn gốc để đối chiếu.
Câu hỏi và sổ tay do cùng một người soạn, nên điểm thật có thể thấp hơn. Chi tiết: [docs/assistant.md](docs/assistant.md).

## Còn thiếu

| Việc | Đang ở đâu |
|---|---|
| Quy tắc ĐẠT / LỖI / CẦN KIỂM TRA (`decision.py`) | có đề bài và test, chưa viết; trạm hiện "Chưa có quyết định" |
| Đổi nhãn sang YOLO (`yolo_format.py`) | có đề bài và test, chưa viết; các bản YOLO ở trên train bằng hàm tạm ngoài repo |
| Precision, recall (`metrics.py`) | có đề bài và test, chưa viết |
| Chọn ngưỡng, chấm lần cuối trên tập test | chờ `metrics.py` |
| Xếp nguyên nhân 20 ảnh YOLO làm sai | đã lọc và vẽ ảnh, chưa xếp |
| Gán nhãn 20 ảnh, viết mô tả 6 loại lỗi | trang đã sẵn, chưa làm |
| Train lại từ ảnh QC xác nhận | phần mềm đã sẵn, chưa train vòng nào |
| 6 phiếu việc tập tìm nguyên nhân sự cố | có dữ liệu và đề bài, chưa làm |
| Train bằng card đồ họa, LLM trên card đồ họa | chưa chạy, mọi số ở trên đo bằng CPU |

Ba hàm đầu là bài tự viết. `pytest tests/exercises` báo lỗi cho đến khi viết xong; `pytest` không chạy nhóm này.

## Chạy thử (Windows PowerShell)

Cần Git, Python từ 3.10 và Node.js 22 trở lên.

```powershell
git clone https://github.com/dinhxuanquyen/mini-aoi-station.git
cd mini-aoi-station
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/download_data.py            # tải DeepPCB về data/
python scripts/seed_station.py --hours 4   # tạo sẵn 120 bảng để trang Thống kê có số, bỏ qua cũng được
uvicorn app.main:create_app --factory --app-dir backend
```

Mở cửa sổ PowerShell thứ hai tại thư mục repo:

```powershell
cd frontend
npm install
npm run dev
```

Mở http://localhost:5173, bấm **Chạy băng chuyền**.

Có Docker thì sau khi tải dữ liệu, chạy `docker compose up --build` rồi mở http://localhost:8080.

Trạm dùng B1 khi mới cài. Repo không kèm trọng số YOLO: train theo [docs/training.md](docs/training.md), file `.pt` nằm trong `models/`
sẽ tự hiện ở trang Model. Muốn LLM viết câu trả lời thì chép `.env.example` thành `.env` và làm theo [docs/assistant.md](docs/assistant.md).

### Đo lại B1 và chạy kiểm thử

```powershell
python scripts/check_dataset.py   # đếm ảnh, kiểm tra nhãn
python scripts/show_samples.py    # vẽ 12 ảnh mẫu đủ 6 loại lỗi
python scripts/tune_b1.py         # dò cấu hình B1 trên 100 ảnh train
python scripts/run_b1.py          # đo nhanh B1 trên 50 ảnh val
pytest                            # kiểm thử phần đã xong
```

Các script này ghi đè file trong `reports/step1/`. Thời gian đo phụ thuộc máy nên sẽ khác số ở trên.

## Màn hình khác

![QC xác nhận: ảnh chụp bên trái, ảnh mẫu bên phải](docs/images/qc.png)

![Thống kê theo giờ và cảnh báo](docs/images/thong-ke.png)

[Trang Dữ liệu](docs/images/du-lieu.png) và [trang Trợ lý](docs/images/tro-ly.png).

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

## Cấu trúc và tài liệu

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
models/       trọng số model, không đưa lên GitHub
```

| Muốn biết | Đọc |
|---|---|
| Một bảng đi qua hệ thống thế nào | [docs/station.md](docs/station.md) |
| Cảnh báo, so model, train lại | [docs/improvement.md](docs/improvement.md) |
| Train YOLO | [docs/training.md](docs/training.md) |
| Gán nhãn, xuất COCO và YOLO | [docs/labeling.md](docs/labeling.md) |
| Kiểm tra chất lượng ảnh | [docs/data-quality.md](docs/data-quality.md) |
| Trợ lý và LLM | [docs/assistant.md](docs/assistant.md) |
| Phiếu việc | [docs/tickets](docs/tickets/README.md) |

## Dữ liệu và giấy phép

[DeepPCB](https://github.com/tangsanli5201/DeepPCB): 1.500 cặp ảnh 640x640, 10.013 khung lỗi, 6 loại.
File LICENSE của bộ dữ liệu ghi MIT, nhưng README của họ ghi chỉ dùng cho mục đích nghiên cứu. Các ảnh bảng mạch trong repo này lấy từ bộ dữ liệu đó.

Chia dữ liệu: 800 ảnh train, 200 ảnh val, 500 ảnh test để chấm lần cuối. Train và val không chung nhóm bảng mạch,
để điểm val không cao giả. Tập test theo cách chia gốc của DeepPCB, trong đó 7 trên 11 nhóm bảng cũng có trong train hoặc val.

Ultralytics, dùng để train và chạy YOLO, theo giấy phép AGPL-3.0.
