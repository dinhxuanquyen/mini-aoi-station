# B1 cho mạch đã gắn linh kiện

B1 cũ đổi ảnh thành đen trắng rồi so với một ảnh mẫu. Thử trên 40 ảnh tốt của VisA, nó báo nhầm từ 22 đến 244 khung mỗi ảnh.
B1 mới so ảnh màu với 300 bảng tốt cùng loại.

## Cách làm

1. **Căn ảnh** (`alignment.py`): tìm điểm dễ nhận ra, ghép với ảnh gốc, xoay và dịch cho trùng. Ảnh quay ngược 180 độ vẫn căn được.
2. **Học khoảng màu** (`golden_compare.py`): với mỗi điểm ảnh, ghi lại màu thấp nhất và cao nhất ở 300 bảng tốt.
3. **Tìm chỗ lạ**: điểm nào có màu nằm ngoài khoảng đó vượt mức báo lỗi thì khoanh lại.

Vùng cần soi của từng loại bảng nằm ở `configs/assembly_boards.json`. Ảnh không căn được thì báo lỗi, không được coi là đạt.

## Chọn cấu hình

`python scripts/tune_golden.py`, chỉ dùng train. Mức báo lỗi được đặt để 5% trong 80 ảnh tốt để riêng bị báo. Với mức đó:

| Số ảnh tốt để học | Ảnh lỗi được báo đúng chỗ (bỏ qua lệch 0 / 4 / 8 pixel) |
|---|---|
| 25 | 129 / 134 / 135 trên 166 |
| 100 | 146 / 147 / 143 trên 166 |
| 300 | **152** / 150 / 145 trên 166 |

Nhiều ảnh tốt giúp rõ rệt. Chênh lệch giữa các mức lệch nhỏ, chưa đủ để kết luận.

## Kết quả trên val

`python scripts/run_golden.py`, đo ngày 02/01/2027.

| Số đo | Kết quả |
|---|---|
| Precision, recall | chưa đo, chờ `metrics.py` |
| Ảnh tốt bị báo lỗi | 41 / 580 |
| Ảnh lỗi được báo đúng ít nhất một chỗ | 48 / 54 |
| Nhãn không được khung nào chạm | 49 / 110 |
| Khung trên ảnh lỗi không chạm nhãn nào | 37 |
| Thời gian mỗi ảnh, trung vị, CPU | 41 ms |

- "Chạm" là giao nhau ít nhất 1 pixel, dễ hơn chấm bằng IoU.
- Nhãn bị sót nhiều nhất là xước (21 / 33) và thiếc (18 / 44), phần lớn nằm trên ảnh còn lỗi khác đã được báo.
- **Val đã được nhìn một lần trước khi có số này.** Lần đo đầu cho 44 / 54 và 45 / 580. Mở ảnh sót thì thấy vùng cần soi cắt mất
  đầu chân cắm của pcb1, nên vùng được khoanh lại trên ảnh gốc rồi chọn cấu hình lại trên train. Số ở bảng vì thế hơi lạc quan.

## Chỗ B1 không thấy được

![Bốn trong 6 ảnh lỗi B1 bỏ sót](../reports/assembly/step1/b1_bo_sot.jpg)

Ba trong 6 ảnh bị bỏ sót hoàn toàn là thiếu hoặc cong chân cắm. Chân cắm ở các bảng tốt không đứng đúng một chỗ, nên tại đó
B1 đã từng thấy cả màu chân lẫn màu nền. Khi chân biến mất, màu nền vẫn nằm trong khoảng "từng thấy". B1 xét từng điểm riêng lẻ, không biết
"ở đây phải có 4 chân".

Ảnh báo nhầm: [b1_bao_nham.jpg](../reports/assembly/step1/b1_bao_nham.jpg). Bốn ảnh xem thử đều có khung rất nhỏ: một lỗ bắt vít sáng, một đốm cạnh chip, gốc chân cắm và mép cắt của bảng.

Ảnh trong trang này: VisA, CC BY 4.0, có vẽ thêm khung.
