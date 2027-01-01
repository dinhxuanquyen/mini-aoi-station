# Thống kê và vòng cải tiến

Muốn có dữ liệu nhanh, không chờ băng chuyền: `python scripts/seed_station.py --hours 24`.

## Cảnh báo tính thế nào

Mỗi giờ có một tỷ lệ: số bảng có khung lỗi chia cho số bảng. Tỷ lệ này luôn lên xuống do may rủi, giờ ít bảng thì lên xuống nhiều hơn.
Vì vậy mỗi giờ có giới hạn riêng (trong nhà máy gọi là p-chart):

```
giới hạn = p + 3 x căn bậc hai của p x (1 - p) / n
```

`p` là tỷ lệ bình thường, lấy từ tối đa 24 giờ trước đó, bỏ các giờ đã cảnh báo (code cộng thêm 1 bảng lỗi và 1 bảng tốt để giới hạn không bằng 0). `n` là số bảng của giờ đang xét. Vượt giới hạn thì cảnh báo.
Code nằm ở `src/aoi/monitoring/alerts.py`, các con số ở mục `alert` trong `configs/station.yaml`.

Hai điều cảnh báo này **không** làm được:

- Không phân biệt lỗi thật tăng với máy báo nhầm tăng. Phải mở ảnh ra xem.
- Không biết gì nếu sự cố có sẵn từ đầu, vì khi đó "bình thường" đã bao gồm sự cố.

## Vòng cải tiến

1. QC xem ảnh. Ảnh bị báo nhầm, bỏ sót hoặc nói sai loại tự hiện ở trang Model. Ảnh còn khung chưa chọn loại thì chưa dùng được.
2. `python scripts/build_retrain_set.py --name vong1` ghép các ảnh đó vào 800 ảnh train.
3. `python scripts/train_yolo.py --name v2 --data data/retrain/vong1/data.yaml` train model mới.
4. Trang Model tự thấy `models/v2.pt`. Bấm Đo cho cả hai model, rồi so theo từng loại lỗi.
5. Đưa vào dùng, kèm lý do. Nếu có chuyện thì bấm Quay về bản trước.

Trong Docker, model chỉ hiện sau khi file nằm trong thư mục `models/` trên máy.

## Giữ cho phép so công bằng

- Ảnh đo là nhóm `group44000` và `group50600`. Script ghép dữ liệu dừng lại nếu một ảnh của hai nhóm này, hoặc của tập test,
  lọt vào train. Nó kiểm tra cả tên lẫn nội dung file.
- Hai lần đo khác bộ ảnh hoặc khác ngưỡng thì màn hình từ chối so.
- Bộ train lại chọn epoch tốt nhất trên đúng hai nhóm dùng để so, nên điểm có thể hơi đẹp. Điểm đáng tin nhất vẫn là tập test, chấm một lần cuối.
- Model không được đưa vào dùng khi chưa đo. Bảng cũ luôn giữ tên model đã kiểm tra nó.

## So năm model YOLO với B1

Đo ngày 01/01/2027 trên 100 ảnh của hai nhóm dùng để so (660 nhãn) và 100 ảnh tốt giả lập, ngưỡng 0,25, chạy bằng CPU.

| Model | Train khác nhau ở đâu | Nhãn không khung nào chạm | Khung không chạm nhãn nào | Ảnh tốt bị báo | Thời gian mỗi ảnh |
|---|---|---|---|---|---|
| B1 | không train | 40 / 660 | 125 / 837 | 0 / 100 | 9 ms |
| `v0-cpu` | bản đầu, bị dừng sớm | 27 / 660 | 96 / 788 | 45 / 100 | 56 ms |
| `v1-goc` | bản gốc, train đủ lịch | 30 / 660 | 128 / 818 | 53 / 100 | 44 ms |
| `v1-sach` | thêm 200 ảnh mẫu với nhãn rỗng | 27 / 660 | 133 / 824 | 37 / 100 | 46 ms |
| `v1-mau` | được xem kèm ảnh mẫu, lỗi viền xám khi train | 31 / 660 | 10 / 766 | 2 / 100 | 46 ms |
| `v2-mau` | như `v1-mau`, đã sửa lỗi viền xám | 12 / 660 | 4 / 703 | 0 / 100 | 46 ms |

Tăng ngưỡng thì bớt báo nhầm nhưng sót nhiều hơn. Mỗi ô ghi: ảnh tốt bị báo / nhãn không khung nào chạm.

| Ngưỡng | `v1-goc` | `v1-sach` | `v1-mau` | `v2-mau` |
|---|---|---|---|---|
| 0,25 | 53 / 30 | 37 / 27 | 2 / 31 | 0 / 12 |
| 0,40 | 39 / 69 | 22 / 45 | 1 / 82 | 0 / 13 |
| 0,50 | 35 / 95 | 16 / 62 | 1 / 163 | 0 / 26 |
| 0,60 | 28 / 143 | 6 / 90 | 0 / 278 | 0 / 37 |

### Đọc kết quả

- Giả thuyết ban đầu: YOLO báo nhầm vì chưa từng thấy ảnh sạch. Kết quả: **chỉ đúng một phần**. Thêm ảnh sạch giảm báo nhầm từ 53 xuống 37,
  vẫn quá nhiều để dùng. Mỗi kiểu mới train một lần, và hai bản cùng dữ liệu gốc đã lệch nhau 45 với 53, nên mức giảm này cũng chưa chắc chắn.
- Cho model xem kèm ảnh mẫu thì báo nhầm gần như hết, mà không sót thêm đáng kể. Khác biệt này lớn hơn nhiều so với độ lệch giữa các lần train.
- `v1-mau` bị lỗi lúc train: viền xám chèn vào ảnh làm khung bị hẹp. Sửa xong thành `v2-mau` thì số nhãn bị sót giảm từ 31 xuống 12,
  và tăng ngưỡng lên 0,40 gần như không mất gì. Dùng `v2-mau`, đừng dùng `v1-mau`.
- `v2-mau` sót ít hơn B1 (12 so với 40) và ít khung thừa hơn nhiều (4 so với 125), nhưng chậm hơn khoảng 5 lần.

Chạy trên trạm, cùng 40 bảng giả lập, ngưỡng 0,25:

| | Bảng tốt bị báo | Bảng có lỗi bắt được |
|---|---|---|
| B1 | 0 / 36 | 4 / 4 |
| `v1-mau` | 5 / 36 | 4 / 4 |
| `v2-mau` | 2 / 36 | 4 / 4 |

Mỗi bảng có 24 ảnh, nên báo nhầm rất hiếm ở từng ảnh vẫn có thể thành vài bảng bị chặn. 40 bảng là ít, chưa đủ để kết luận B1 hay `v2-mau` tốt hơn ở điểm này.

### Chưa chắc

- "Chạm" chỉ cần giao nhau 1 pixel. Precision và recall: chưa đo.
- Ảnh tốt giả lập được làm từ chính ảnh mẫu, nên B1 và hai bản `-mau` có lợi thế. Ảnh tốt chụp thật có thể cho kết quả xấu hơn.
- Hai nhóm ảnh này cũng nằm trong tập val dùng để chọn epoch, nên điểm của các model YOLO có thể hơi đẹp. Tập test chưa đụng tới.
- Thời gian đo trên máy chủ dùng chung, chỉ nên so giữa các dòng trong cùng bảng.
