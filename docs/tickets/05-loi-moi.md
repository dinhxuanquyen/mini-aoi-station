# Phiếu 5: Có loại lỗi mới

**Người gửi:** trưởng nhóm chất lượng. **Mức độ:** làm trong tuần.

> Khách trả lại hàng vì có linh kiện nứt và cháy. Danh mục lỗi của model đang chạy không có loại này.
> Cần model bắt được, mà không được kém đi ở 5 loại cũ.

Phiếu này giả lập "lỗi mới" bằng cách train một model chưa từng thấy nhãn linh kiện hỏng (loại 6).
Cần train được YOLO, xem [training.md](../training.md).

## Chuẩn bị model cũ

```powershell
python scripts/build_retrain_set.py --name thieu-loai-6 --hide-class 6 --no-qc
python scripts/train_yolo.py --name thieu-loai-6 --data data/retrain/thieu-loai-6/data.yaml
```

Mở trạm, vào trang Model, đo `thieu-loai-6` và đưa vào dùng. Sau đó cho băng chuyền chạy.

## Việc cần làm

1. Xem bảng trong màn hình QC. Model làm gì khi gặp linh kiện hỏng: bỏ qua, hay gọi nhầm thành loại khác?
2. Viết định nghĩa ngắn của loại lỗi mới để người gán nhãn làm giống nhau.
3. Sửa nhãn trong QC cho đến khi đủ ảnh. Tự quyết bao nhiêu là đủ và ghi lý do.
4. Ghép ảnh và train lại: `python scripts/build_retrain_set.py --name vong1`, rồi `train_yolo.py` với bộ mới.
5. So hai model trên trang Model, theo từng loại lỗi. Kết luận có đổi model không.
6. Đưa model mới vào dùng, rồi thử quay về bản cũ một lần.

## Cẩn thận

Ghép `vong1` mà không thêm `--hide-class 6` thì nhãn linh kiện hỏng của các ảnh train gốc được dùng lại. Như vậy là giả sử
nhà máy đã gán lại toàn bộ ảnh cũ. Thêm cờ đó thì nhãn linh kiện hỏng bị bỏ ở mọi ảnh, kể cả ảnh QC vừa sửa.
Hãy ước việc gán lại toàn bộ ảnh lỗi cũ tốn bao nhiêu công, và ghi trong báo cáo là kết quả dựa trên giả sử này.

Loại này chỉ có 9 ảnh train và 5 ảnh val, nên số đo riêng cho nó dao động rất mạnh. Một ảnh đúng hay sai đã đổi kết quả 20%.

## Câu hỏi để tự kiểm tra

- Ảnh cũ có lỗi mới nhưng chưa ai gán nhãn sẽ dạy model điều gì?
- Loại mới tốt lên, một loại cũ kém đi. Ai là người được quyền chấp nhận?
