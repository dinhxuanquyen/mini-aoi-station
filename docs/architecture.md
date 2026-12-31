# Cấu trúc repo

## Hiện có

```
mini-aoi-factory/
├── .github/            CI (kiểm tra tự động) và mẫu pull request
├── docs/               tài liệu
├── src/aoi/            thư viện chính
│   ├── data/           đọc dữ liệu và nhãn
│   └── inspection/     các cách kiểm tra (B1: so mẫu, bản nháp)
├── scripts/            lệnh chạy từ terminal
├── tests/unit/         kiểm thử từng hàm
├── reports/            kết quả đã xuất, theo từng bước
├── data/               dữ liệu tải về, không commit
├── CONTRIBUTING.md     quy ước nhánh và commit
└── pyproject.toml      thư viện cần cài và cấu hình công cụ
```

Quy tắc: logic nằm trong `src/aoi/`. `scripts/` chỉ gọi thư viện và ghi kết quả.

## Dự kiến, chưa làm

Chỉ tạo thư mục khi bắt đầu làm phần đó.

| Vị trí | Module |
|---|---|
| `src/aoi/inspection/` | B2: YOLO |
| `backend/` | API FastAPI và SQLite cho C, D, E, F, G |
| `frontend/` | giao diện React + Vite |
| `docker-compose.yml` | chạy toàn bộ hệ thống |
