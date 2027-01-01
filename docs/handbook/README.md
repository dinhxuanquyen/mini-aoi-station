# Sổ tay xử lý lỗi (giả lập)

Nguồn duy nhất mà trợ lý hỏi đáp được dùng để trả lời. Toàn bộ do dự án tự soạn: **không phải quy trình của nhà máy thật**,
các con số là tự đặt để có cái mà hỏi.

## Thêm hoặc sửa tài liệu

- Mỗi file là một quy trình, tên dạng `SOP-12-ten-ngan.md`, dòng đầu là `# SOP-12: Tên quy trình`.
- Mỗi mục `##` là một đoạn mà trợ lý có thể dẫn nguồn. Viết đủ ý trong mục, đừng viết "xem ở trên".
- Giữ dòng ghi chú "Tài liệu giả lập" ở đầu file.
- Sửa xong khởi động lại backend, rồi chạy `python scripts/eval_assistant.py` xem có câu nào trả lời kém đi không.
