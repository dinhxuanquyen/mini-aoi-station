# Kiểm tra chất lượng ảnh

Chạy trước khi gán nhãn hoặc trước khi đem ảnh đi train:

```powershell
python scripts/check_quality.py --split train                  # ảnh DeepPCB
python scripts/check_quality.py --folder data/incoming/lo-06   # lô ảnh mới nhận
```

Hoặc mở trang **Dữ liệu** trên web: chọn tập ảnh, bấm Kiểm tra, xem ảnh bị báo và từng cặp trùng đặt cạnh nhau.
Lô ảnh mới thì chép vào `data/incoming/<tên lô>/` trước.

Script luôn so lô ảnh với val và test. Ảnh trùng với hai tập này mà đem train thì điểm số cao giả.

Kết quả in ra màn hình và lưu ở `reports/step6/`. Script chỉ báo, không xóa hay sửa ảnh nào.

## Đo cái gì

| Tên | Cách đo | Báo khi |
|---|---|---|
| Hỏng | không mở được, hoặc file JPEG bị cụt phần cuối | luôn báo |
| Trơn | cả ảnh gần như một màu | chênh lệch sáng tối dưới 40 |
| Mờ | mép rõ nhất đổi từ đen sang trắng nhanh tới đâu, 1 là trong đúng một pixel | dưới 0,45 |
| Tối | chia ảnh thành 16 ô, lấy độ sáng nền của ô tối nhất | dưới 205 trên 255 |
| Trùng | giống hệt: cùng nội dung file. Gần giống: so ảnh thu nhỏ 32x32 | độ giống từ 0,97 |

Cách đo mờ hay gặp nhất là phương sai của Laplacian. Ở đây không dùng được: trên ảnh train gốc, số này đi từ 34 đến 19.082
chỉ vì bảng thưa hay dày đường đồng, nên bảng thưa luôn bị coi là mờ.

## Bắt được bao nhiêu

Ba giới hạn trên chọn bằng ảnh train, rồi đo trên 200 ảnh val bị làm hỏng bằng máy tính: `python scripts/eval_quality.py`.
Kết quả: [reports/step6/quality_eval.md](../reports/step6/quality_eval.md).

- 0/200 ảnh gốc bị báo mờ hoặc tối.
- Mờ từ sigma 1 trở lên và tối 50% trở lên: bắt được 200/200. Mờ rất nhẹ (sigma 0,8) thì không bắt được ảnh nào.
- Đây là ảnh hỏng giả lập. Chưa đo trên ảnh chụp hỏng thật.

## Kết quả trên DeepPCB

Cả 1.500 ảnh: không có ảnh hỏng, mờ hay tối. Không có hai file giống hệt nhau. Không có cặp gần giống nào giữa train, val và test.

Trong cùng một tập có 16 cặp gần giống (13 ở train, 2 ở val, 1 ở test). Mở vài cặp ra xem thì đường đồng gần như trùng nhau
nhưng lỗi khác nhau, nên không phải ảnh thừa và được giữ lại.

## Điều cần cẩn thận

- "Gần giống" không có nghĩa là thừa. Phải mở hai ảnh ra xem.
- Ảnh nhiễu hạt nặng có thể bị báo nhầm là tối (68/200), vì ô toàn đồng bị nhiễu trông giống ô có nền tối.
- Bản sao bị dịch 6 pixel chỉ nhận ra 135/200.
- Không có cách đo riêng cho nhiễu hạt và ảnh chụp lệch.
