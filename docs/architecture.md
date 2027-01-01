# Cấu trúc repo

Số trong ngoặc là bước sẽ tạo thư mục, "có" là đã nằm trong repo.

```
mini-aoi-factory/
├── .github/            (có)  kiểm tra tự động, mẫu pull request
├── configs/            (có)  cấu hình train; sau này thêm ngưỡng, kịch bản sự cố
├── data/               (có)  dữ liệu tải về, không commit
├── models/             (có)  trọng số model, không commit
├── docs/               (có)  kiến trúc, hướng dẫn
│   ├── defects/        (có)  danh mục lỗi có ảnh ví dụ
│   ├── tickets/        (4)   báo cáo từng phiếu việc
│   └── knowledge/      (7)   tài liệu xử lý lỗi giả lập
├── reports/            (có)  số đo và hình, chia theo bước
├── scripts/            (có)  lệnh chạy từ terminal
├── src/aoi/            (có)  thư viện lõi, không biết gì về web
│   ├── data/           (có)  đọc dữ liệu, chia tập, đổi nhãn, lưu nhãn vẽ tay
│   ├── inspection/     (có)  B1 so mẫu, B2 YOLO; sau này thêm quy tắc quyết định
│   ├── evaluation/     (có)  đếm thô; precision, recall (đề bài); chấm B1 và B2
│   ├── simulation/     (có)  bảng ĐẠT giả lập; sau này thêm băng chuyền, sự cố
│   ├── training/       (có)  xuất dữ liệu cho YOLO; sau này thêm so model cũ với mới
│   └── assistant/      (7)   tìm tài liệu, trả lời có dẫn nguồn
├── backend/            (4)   FastAPI và SQLite
├── frontend/           (4)   React + Vite
├── tests/
│   ├── unit/           (có)  kiểm thử từng hàm
│   ├── exercises/      (có)  test cho bài tự viết, chạy riêng
│   ├── integration/    (4)   API cùng cơ sở dữ liệu
│   └── e2e/            (4)   một bảng mạch đi trọn hệ thống
└── docker-compose.yml  (4)   chạy cả hệ thống
```

## Quy tắc

1. Phụ thuộc một chiều: `frontend` gọi `backend`, `backend` gọi `src/aoi`, không ngược lại.
2. Logic nằm trong `src/aoi`. `scripts` và API chỉ gọi lại.
3. Chỉ tạo thư mục khi bắt đầu phần đó.

## Chia dữ liệu

| Tập | Số ảnh | Dùng để |
|---|---|---|
| train | 800 | dò cấu hình B1, train YOLO |
| val | 200 (`group44000`, `group50600`, `group77000`) | đo trong lúc làm, chọn ngưỡng |
| test | 500 | chấm lần cuối, không dùng để chỉnh |

Train và val không chung nhóm bảng mạch. Tập test giữ theo cách chia gốc của DeepPCB, nên 7 trong 11 nhóm của nó
cũng có mặt trong trainval. Bốn nhóm chỉ có trong test là `group12000`, `group12100`, `group12300`, `group90100`.
