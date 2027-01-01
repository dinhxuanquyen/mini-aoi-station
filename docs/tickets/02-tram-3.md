# Phiếu 2: Trạm ST-03 báo lỗi gần như mọi bảng

**Người gửi:** trưởng ca. **Mức độ:** khẩn, dây chuyền đang chờ.

> Chiều 12/01, ST-03 báo lỗi liên tục, hai trạm kia vẫn bình thường. Giờ thấy êm rồi nhưng không ai biết vì sao.
> Khách hỏi lô hàng chiều hôm đó có dùng được không.

**Nạp dữ liệu:** `python scripts/load_ticket.py 2`

## Việc cần làm

1. Tìm bảng đầu tiên và bảng cuối cùng bị ảnh hưởng. Ghi số seri và giờ, không chỉ ghi "buổi chiều".
2. Nói rõ cái gì đã thay đổi, bằng một con số đo được, không chỉ "nhìn thấy khác".
3. Lập danh sách số seri phải kiểm lại.
4. Trả lời khách: trong lúc đó, lỗi thật có thể bị lọt không? Vì sao?

## Câu hỏi để tự kiểm tra

- Ranh giới theo giờ của trang Thống kê có đủ chính xác để tìm bảng đầu tiên không?
- Nếu tăng ngưỡng hoặc nới cấu hình để máy thôi báo, chuyện gì sẽ xảy ra với lỗi thật?
