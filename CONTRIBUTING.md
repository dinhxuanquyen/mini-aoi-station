# Quy ước làm việc

## Nhánh

Repo có một người phát triển nên commit được đẩy thẳng lên `main`, không cần pull request.

- `main` luôn chạy được: chỉ đẩy khi kiểm tra ở cuối trang này đã qua.
- Việc dài hoặc thử nghiệm có thể làm trên nhánh tạm, xong thì đưa về `main` bằng rebase để lịch sử thẳng hàng.
- Không sửa lại lịch sử đã đẩy lên `main`.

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
