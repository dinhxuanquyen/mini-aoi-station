# Mini AOI Factory

Phần mềm học tập mô phỏng trạm kiểm tra linh kiện và mối hàn bằng ảnh, sau khi gắn linh kiện
(AOI: Automated Optical Inspection, kiểm tra quang học tự động). Nhà máy, số seri và sổ tay quy trình đều là giả định.

*A learning project that simulates an optical inspection station for assembled circuit boards: missing parts, solder bridges,
bent pins, scratches. It compares a golden-board method (OpenCV) with a YOLO nano model on the public VisA dataset, lets an
operator confirm or reject each finding, and feeds the mistakes back into training.*

![Trạm kiểm tra: tấm mạch 8 ảnh, khung lỗi kèm loại và độ tin cậy](docs/images/tram.png)

## Làm được gì

```mermaid
flowchart LR
    A[Băng chuyền giả lập<br>8 mạch mỗi tấm] --> B{Kiểm tra}
    B --> B1[B1: so với bảng tốt<br>OpenCV]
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

## Kết quả trên tập test

1.606 ảnh tốt và 156 ảnh lỗi, chỉ chấm một lần sau khi đã chốt model và ngưỡng trên tập val. Đo ngày 02/01/2027, chạy bằng CPU.

| Số đo | B1 so với bảng tốt | YOLO26 nano (`v2-960`) | Dùng cả hai |
|---|---|---|---|
| Ảnh lỗi bắt được | 122 / 156 | 126 / 156 | 141 / 156 |
| Ảnh tốt bị báo nhầm | 80 / 1606 | 9 / 1606 | 89 / 1606 |
| Tấm 8 mạch tốt bị giữ lại (tính từ số trên) | 32,8% | 5,0% | 36,7% |
| Precision, khớp khi IoU > 0,33 | 28,9% | 82,9% | 30,9% |
| Recall | 36,1% | 53,8% | 58,7% |
| Thời gian mỗi ảnh, trung vị | 47 ms | 35 ms | 78 ms |

- YOLO báo nhầm ít hơn B1 khoảng 9 lần và bắt được gần bằng số ảnh lỗi.
- YOLO vẫn cho qua 30 trên 156 ảnh lỗi, nên **chưa thay được người kiểm tra**. Nó sót 54 trên 64 chỗ lỗi nhỏ hơn 20 pixel.
- B1 không cần ảnh lỗi để học, và bắt được vật lạ, linh kiện hỏng tốt hơn YOLO.
- Khi ảnh bị nhiễu nặng, YOLO không báo gì cả. Trạm hiện chưa phát hiện được tình huống này nếu chỉ dùng YOLO.

Chi tiết theo loại lỗi, cách chọn ngưỡng, phân tích ảnh sai và khi trạm gặp sự cố: [docs/results.md](docs/results.md).

## Kết quả trợ lý hỏi đáp

Chấm bằng 28 câu để riêng, không dùng khi chỉnh máy. Chỉ tìm trong sổ tay, chưa bật LLM.

| Số đo | Kết quả |
|---|---|
| Câu có trong sổ tay: dẫn đúng mục | 13 / 17 |
| Câu bẫy không có trong sổ tay: nói không biết | 10 / 11 |

Có thể bật LLM nội bộ (Ollama) để viết câu trả lời, phần này chưa đo lại với sổ tay mới. Câu hỏi và sổ tay do cùng một người soạn,
nên điểm thật có thể thấp hơn. Chi tiết: [docs/assistant.md](docs/assistant.md).

## Còn thiếu

| Việc | Đang ở đâu |
|---|---|
| Lỗi thiếu thiếc, hàn nguội, dựng đứng, lệch vị trí | bộ ảnh không có, cần tìm thêm dữ liệu |
| Phát hiện ảnh nhiễu trước khi đưa cho YOLO | chưa làm |
| Bắt lỗi nhỏ hơn 20 pixel | đã thử ảnh to hơn, gần như không giúp; chưa thử cắt ảnh sát mạch |
| Train lại từ ảnh QC xác nhận | phần mềm đã sẵn, chưa train vòng nào |
| Gán nhãn 20 ảnh để đo độ khớp giữa hai người | trang đã sẵn, chưa làm |
| 6 phiếu việc tập tìm nguyên nhân sự cố | có dữ liệu và đề bài, chưa làm |
| Chạy bằng card đồ họa, LLM với sổ tay mới | chưa đo |

## Chạy thử (Windows PowerShell)

Cần Git, Python từ 3.10 và Node.js 22 trở lên.

```powershell
git clone https://github.com/dinhxuanquyen/mini-aoi-station.git
cd mini-aoi-station
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/download_visa.py            # tải 1,9 GB, giữ lại phần mạch điện
python scripts/prepare_visa.py             # xuất nhãn, khoảng 3 phút
python scripts/tune_golden.py              # B1 học 300 ảnh tốt mỗi loại mạch, khoảng 2 phút
python scripts/seed_station.py --hours 4   # tạo sẵn 120 tấm để trang Thống kê có số, bỏ qua cũng được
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

### Đo lại và chạy kiểm thử

```powershell
python scripts/run_golden.py                          # đo B1 trên val
python scripts/prepare_yolo.py                        # xuất nhãn YOLO
python scripts/train_yolo.py --name v1                # train, xem docs/training.md
python scripts/compare_methods.py --name v1 --conf 0.25   # so hai cách
pytest                                                # kiểm thử
```

## Màn hình khác

![QC xác nhận: ảnh chụp bên trái, bảng tốt cùng loại bên phải](docs/images/qc.png)

![Thống kê theo giờ và cảnh báo](docs/images/thong-ke.png)

[Trang Dữ liệu](docs/images/du-lieu.png) và [trang Trợ lý](docs/images/tro-ly.png).

## 6 loại lỗi (缺陷类型)

![Ví dụ sáu loại lỗi](docs/images/assembly-defects.jpg)

| Tên trong code | Tiếng Việt | 中文 |
|---|---|---|
| missing | thiếu linh kiện | 漏件 |
| solder | thiếc thừa, dính chân | 多锡/连锡 |
| bent | cong chân, bẻ lệch | 脚歪 |
| scratch | xước | 刮伤 |
| extra | vật lạ | 异物 |
| damage | linh kiện hỏng | 损件 |

Bộ ảnh **không có** thiếu thiếc, hàn nguội, linh kiện dựng đứng hay lệch vị trí, nên trạm không nhận ra các lỗi này.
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
| Bộ ảnh, cách chia tập | [docs/dataset.md](docs/dataset.md) |
| B1 so với bảng tốt thế nào | [docs/b1.md](docs/b1.md) |
| Kết quả so B1 và YOLO | [docs/results.md](docs/results.md) |
| Cảnh báo, so model, train lại | [docs/improvement.md](docs/improvement.md) |
| Train YOLO | [docs/training.md](docs/training.md) |
| Gán nhãn, xuất COCO và YOLO | [docs/labeling.md](docs/labeling.md) |
| Kiểm tra chất lượng ảnh | [docs/data-quality.md](docs/data-quality.md) |
| Trợ lý và LLM | [docs/assistant.md](docs/assistant.md) |
| Phiếu việc | [docs/tickets](docs/tickets/README.md) |

## Dữ liệu và giấy phép

[VisA](https://github.com/amazon-science/spot-diff) (Zou và cộng sự, 2022), giấy phép CC BY 4.0. Dự án dùng 4 loại mạch: 4.016 ảnh tốt và 400 ảnh lỗi.
Ảnh mạch trong repo này lấy từ bộ dữ liệu đó, có vẽ thêm khung. Lỗi được người làm bộ ảnh tạo bằng tay, không phải lỗi phát sinh trong xưởng.

Ultralytics, dùng để train và chạy YOLO, theo giấy phép AGPL-3.0.

## Giai đoạn 1: bảng mạch trần

Bản đầu của dự án kiểm tra đường mạch trên bảng trần (bộ ảnh DeepPCB) bằng so ảnh mẫu và YOLO.
Code và kết quả của bản đó: [commit e35caa6](https://github.com/dinhxuanquyen/mini-aoi-station/tree/e35caa6).
