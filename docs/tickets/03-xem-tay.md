# Phiếu 3: QC phải xem tay nhiều bảng hơn hẳn

**Người gửi:** tổ trưởng QC. **Mức độ:** làm trong ngày.

> Chiều 13/01 bảng dồn lại chỗ QC, phải gọi thêm người. Nhưng tỷ lệ bảng có khung lỗi trên biểu đồ không tăng mấy.
> Hệ thống có báo một cảnh báo lúc 14 giờ ở ST-01. Có phải tại nó không?

**Nạp dữ liệu:** `python scripts/load_ticket.py 3`

## Việc cần làm

1. Kiểm tra cảnh báo lúc 14 giờ ở ST-01: có thật sự liên quan không?
2. Tìm vì sao QC phải xem tay nhiều hơn. Chỉ ra đúng trạm, đúng vị trí trên bảng, đúng giờ bắt đầu.
3. Giải thích vì sao hệ thống cảnh báo không bắt được chuyện này.
4. Đề nghị thêm một cảnh báo để lần sau biết sớm. Ghi công thức và ngưỡng bằng lời.

## Câu hỏi để tự kiểm tra

- Trong cả ngày có trường hợp nào giống vậy nhưng nằm ngoài quy luật vừa tìm ra không? Nó có cùng nguyên nhân không?
- Nếu trạm cứ cho các bảng này ĐẠT để đỡ dồn hàng thì nguy hiểm ở đâu?
