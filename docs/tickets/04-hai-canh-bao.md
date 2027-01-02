# Phiếu 4: Hai cảnh báo trong một ngày

**Người gửi:** quản lý sản xuất. **Mức độ:** làm trong ngày.

> Ngày 14/01, hệ thống cảnh báo ST-02 lúc 13 giờ và ST-01 lúc 21 đến 23 giờ.
> Tôi có một kỹ sư sửa máy và một kỹ sư công đoạn. Gửi ai đi đâu?

**Nạp dữ liệu:** `python scripts/load_ticket.py 4`

## Việc cần làm

1. Với mỗi cảnh báo, kết luận: công đoạn phía trước làm ra hàng hỏng, hay trạm kiểm tra có vấn đề?
2. Đưa bằng chứng riêng cho từng cảnh báo. Không được suy từ cảnh báo này sang cảnh báo kia.
3. Trả lời thẳng câu hỏi của quản lý.
4. Dùng nút lập báo cáo tuần, rồi tự viết phần "Nhận xét" cho ngày này.

## Câu hỏi để tự kiểm tra

- Trang Thống kê còn cảnh báo ST-01 lúc 17 và 19 giờ. Mỗi giờ mỗi trạm chỉ có 5 bảng. Một cảnh báo ở đây có thể do may rủi không? Nhìn vào đâu để tin nó là thật?
- Nếu chỉ nhìn biểu đồ mà không mở ảnh, hai cảnh báo này có khác nhau không?
