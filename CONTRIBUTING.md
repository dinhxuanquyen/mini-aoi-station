# Quy ước làm việc

## Nhánh

- `main`: luôn chạy được.
- Việc mới làm trên nhánh riêng: `feat/<tên-ngắn>`, `fix/<tên-ngắn>`, `docs/<tên-ngắn>`.

## Commit

Theo [Conventional Commits](https://www.conventionalcommits.org/), tiếng Anh, mỗi commit một việc:

```
<loại>(<phạm vi>): <nội dung>
```

| Loại | Dùng khi |
|---|---|
| `feat` | thêm chức năng |
| `fix` | sửa lỗi |
| `refactor` | sắp xếp lại code, không đổi chức năng |
| `test` | thêm hoặc sửa kiểm thử |
| `docs` | tài liệu |
| `ci` | kiểm tra tự động trên GitHub |
| `chore` | việc phụ, cấu hình |

## Trước khi đẩy code

```
ruff check .
ruff format .
pytest
```

Không commit: `.env`, dữ liệu trong `data/`, file `.zip`, trọng số model `.pt`.
