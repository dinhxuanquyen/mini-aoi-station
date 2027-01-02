# Kiểm tra chất lượng ảnh

Chạy trước khi gán nhãn hoặc trước khi đem ảnh đi train:

```powershell
python scripts/check_quality.py --split train                  # ảnh VisA
python scripts/check_quality.py --folder data/assembly/incoming/lo-06   # lô ảnh mới nhận
```

Hoặc mở trang **Dữ liệu** trên web: chọn tập ảnh, bấm Kiểm tra, xem ảnh bị báo và từng cặp trùng đặt cạnh nhau.
Lô ảnh mới thì chép vào `data/assembly/incoming/<tên lô>/pcb1/` trước, tên thư mục con là loại bảng.

Script luôn so lô ảnh với val và test. Ảnh trùng với hai tập này mà đem train thì điểm số cao giả.

Kết quả in ra màn hình và lưu ở `reports/quality/`. Script chỉ báo, không xóa hay sửa ảnh nào.

## Đo cái gì

| Tên | Cách đo | Báo khi |
|---|---|---|
| Hỏng | không mở được, hoặc file JPEG bị cụt phần cuối | luôn báo |
| Trơn | cả ảnh gần như một màu | chênh lệch sáng tối dưới 40 |
| Mờ | mép rõ nhất đổi từ đen sang trắng nhanh tới đâu, 1 là trong đúng một pixel | dưới 0,42 |
| Tối | chia ảnh thành 16 ô, lấy độ sáng của ô tối nhất | pcb1: 105, pcb2: 68, pcb3: 70, pcb4: 26 |
| Trùng | giống hệt: cùng nội dung file. Gần giống: so chi tiết nhỏ của ảnh thu về 64x64 | độ giống từ 0,98 |

Mỗi loại mạch chụp trên nền sáng khác nhau, nên mức tối đặt riêng. Không biết loại mạch thì lấy mức thấp nhất.

## Bắt được bao nhiêu

Giới hạn chọn bằng ảnh train, rồi đo trên 159 ảnh val bị làm hỏng bằng máy tính: `python scripts/eval_quality.py`.
Kết quả: [quality_eval.md](../reports/quality/quality_eval.md).

- Ảnh gốc bị báo oan: 1/159.
- Mờ nhẹ (sigma 1) bắt được 150/159, mờ vừa trở lên bắt được hết.
- Tối đều 50%: 159/159. Tối dần về một góc, mất 30% sáng: chỉ 106/159.
- Nhiễu hạt và ảnh chụp lệch: **không bắt được**, vì không có cách đo riêng.
- Đây là ảnh hỏng giả lập. Chưa đo trên ảnh chụp hỏng thật.

## Kết quả trên VisA

Không có file hỏng, không có hai file giống hệt nhau.

| Tập | Ảnh | Bị báo mờ | Bị báo tối | Cặp gần giống trong tập |
|---|---|---|---|---|
| train | 1.903 | 6 | 1 | 2 |
| val | 634 | 3 | 0 | 1 |
| test | 1.762 | 5 | 3 | 1 |

Mọi ảnh bị báo mờ đều là pcb4. Có hai ảnh train gần giống một ảnh val (`pcb4_good_0766`), xem [dataset.md](dataset.md).
Không có ảnh nào gần giống tập test.

## Điều cần cẩn thận

- "Gần giống" ở đây chỉ bắt được **cùng một tấm ảnh đã bị sửa nhẹ**: nén lại, làm tối, làm mờ. Bản sao bị dịch 5 pixel là không nhận ra (0/159).
- Hai ảnh chụp cùng một mạch ở hai lần khác nhau thì công cụ này không thấy. Việc đó do `similar_boards.py` lo, xem [dataset.md](dataset.md).
