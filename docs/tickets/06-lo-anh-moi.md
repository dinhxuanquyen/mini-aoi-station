# Phiếu 6: Lô ảnh mới để train thêm

**Người gửi:** kỹ sư bên dây chuyền hai. **Mức độ:** làm trong tuần.

> Bên tôi gửi 90 ảnh, camera A chụp mạch pcb1, camera B chụp mạch pcb3, đánh số theo thứ tự chụp. Đã xem qua, ảnh đẹp cả.
> Ghép luôn vào tập train giúp, càng nhiều ảnh càng tốt.

**Tạo dữ liệu:** `python scripts/make_incoming_lot.py`, ảnh nằm trong `data/assembly/incoming/lo-06/`.

Xem bằng trang **Dữ liệu** trên web, hoặc `python scripts/check_quality.py --folder data/assembly/incoming/lo-06`.

## Việc cần làm

1. Lập danh sách ảnh được nhận và ảnh bị loại. Mỗi ảnh bị loại ghi một lý do.
2. Với mỗi loại vấn đề, nói nguyên nhân nằm ở đâu: camera nào, bắt đầu từ ảnh số mấy.
3. Mở vài ảnh ngay trước và ngay sau chỗ công cụ bắt đầu báo. Công cụ có bỏ sót ảnh nào không?
4. Trong các vấn đề tìm được, cái nào làm kết quả của dự án sai nặng nhất nếu cứ ghép vào train? Vì sao?
5. Viết cho người gửi ba câu: nhận bao nhiêu ảnh, trả lại bao nhiêu, họ cần sửa gì.

## Cẩn thận

Dây chuyền hai là giả định. Các ảnh còn lại của lô thật ra lấy từ tập train của VisA, nên trong bài này không cần so lô mới
với train. Ngoài đời thì phải so.

## Câu hỏi để tự kiểm tra

- Loại một ảnh mờ thì mất gì? Giữ lại thì được gì, nếu camera thật đôi khi cũng mờ?
- Ảnh gần giống một ảnh val nhưng không giống hệt từng byte thì có tính là trùng không?
