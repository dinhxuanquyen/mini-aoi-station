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

## So các model YOLO với B1

Đo ngày 01/01/2027 trên 100 ảnh của hai nhóm dùng để so (660 nhãn) và 100 ảnh tốt giả lập, ngưỡng 0,25, chạy bằng CPU.

| Model | Train khác nhau ở đâu | Nhãn không khung nào chạm | Khung không chạm nhãn nào | Ảnh tốt bị báo | Thời gian mỗi ảnh |
|---|---|---|---|---|---|
| B1 | không train | 40 / 660 | 125 / 837 | 0 / 100 | 9 ms |
| `v0-cpu` | bản đầu, bị dừng sớm | 27 / 660 | 96 / 788 | 60 / 100 | 56 ms |
| `v1-goc` | bản gốc, train đủ lịch | 30 / 660 | 128 / 818 | 61 / 100 | 44 ms |
| `v1-sach` | thêm 200 ảnh mẫu với nhãn rỗng | 27 / 660 | 133 / 824 | 43 / 100 | 46 ms |
| `v1-mau` | được xem kèm ảnh mẫu, lỗi viền xám khi train | 31 / 660 | 10 / 766 | 1 / 100 | 46 ms |
| `v2-mau` | như `v1-mau`, đã sửa lỗi viền xám | 12 / 660 | 4 / 703 | 0 / 100 | 46 ms |

`v2-goc` là bản đối chứng của `v2-mau`: cùng cách biến đổi ảnh, không xem ảnh mẫu. Nó báo nhầm 68 / 100 ảnh tốt và không chạm 22 / 660 nhãn.
Số đo trên đủ 200 ảnh val của từng model nằm ở `reports/step2/`.

Tăng ngưỡng thì bớt báo nhầm nhưng sót nhiều hơn. Mỗi ô ghi: ảnh tốt bị báo / nhãn không khung nào chạm.

| Ngưỡng | `v1-goc` | `v1-sach` | `v1-mau` | `v2-mau` |
|---|---|---|---|---|
| 0,25 | 61 / 30 | 43 / 27 | 1 / 31 | 0 / 12 |
| 0,40 | 45 / 69 | 32 / 45 | 0 / 82 | 0 / 13 |
| 0,50 | 34 / 95 | 28 / 62 | 0 / 163 | 0 / 26 |
| 0,60 | 27 / 143 | 14 / 90 | 0 / 278 | 0 / 37 |

- Thêm ảnh sạch lúc train giảm báo nhầm từ 61 xuống 43, vẫn quá nhiều để dùng. Mỗi kiểu mới train một lần nên mức giảm này chưa chắc chắn.
- Cho model xem kèm ảnh mẫu thì báo nhầm gần như hết. Đây là khác biệt lớn nhất trong bảng.
- `v1-mau` bị viền xám chèn vào ảnh lúc train làm khung bị hẹp. Dùng `v2-mau`, đừng dùng `v1-mau`.

## Một lần thước đo sai

Lần đầu chạy 40 bảng, `v2-mau` "báo nhầm" 2 / 36 bảng tốt. Mở ảnh ra xem thì một trong hai chỗ là **đứt mạch thật**:
bộ giả lập thêm nhiễu ở mép, vô tình cắt đứt một đoạn mạch chỉ rộng 2 pixel. Model bắt đúng, còn B1 bỏ sót.

Kiểm tra lại thì 197 / 1.000 ảnh "tốt" do bộ giả lập cũ tạo ra có số mảnh mạch hoặc số mảnh nền khác ảnh mẫu, phần lớn là mất chấm nhỏ.
Bộ giả lập mới giữ nguyên chỗ mảnh và so số mảnh với mẫu trước khi trả ảnh. Mọi số về ảnh tốt ở trang này đã đo lại.
Riêng dữ liệu phiếu việc đã nạp từ trước vẫn theo bộ cũ.

## So theo cả bảng

`python scripts/compare_boards.py --name v2-mau` cho hai cách soi cùng 240 bảng tốt và 60 bảng có lỗi:

| Cách kiểm tra | Ngưỡng | Bảng tốt bị báo | Khoảng 95% | Bảng lỗi bắt được |
|---|---|---|---|---|
| B1 | không có | 0 / 240 | 0% đến 1,6% | 60 / 60 |
| `v2-mau` | 0,25 | 2 / 240 | 0,2% đến 3,0% | 60 / 60 |
| `v2-mau` | 0,40 | 0 / 240 | 0% đến 1,6% | 60 / 60 |

Hai lần báo nhầm là cùng một chỗ trên cùng một ảnh gốc (`44000064`), độ tin cậy 0,28. Khoảng 95% của hai cách chồng lên nhau,
nên chưa thể nói cách nào báo nhầm ít hơn.

Cột cuối dễ quá nên không phân biệt được: mỗi ảnh lỗi của DeepPCB có khoảng 7 lỗi, chỉ cần thấy một. Bảng thật thường chỉ có một lỗi,
khi đó hãy nhìn tỷ lệ sót từng lỗi trên 200 ảnh val: B1 không chạm 44 / 1185, `v2-mau` không chạm 13 / 1185 ở ngưỡng 0,25.

## Khi trạm gặp sự cố

50 ảnh tốt và 50 ảnh lỗi (263 nhãn) của `group77000`, ngưỡng 0,25. Mỗi ô ghi: ảnh tốt bị báo / nhãn không khung nào chạm.

| Sự cố giả lập | B1 | `v2-mau` |
|---|---|---|
| Bình thường | 0 / 2 | 0 / 0 |
| Đèn yếu, mất 40% sáng ở góc | 0 / 2 | 0 / 0 |
| Đèn yếu, mất 55% | 38 / 2 | 28 / 0 |
| Chụp lệch 4 pixel | 3 / 3 | 0 / 0 |
| Chụp lệch 6 pixel | 13 / 3 | 3 / 3 |
| Nhiễu mức 30 | 0 / 2 | 3 / 0 |
| Nhiễu mức 42 | 41 / 2 | 50 / 1 |

`v2-mau` chịu chụp lệch tốt hơn nhưng nhạy với nhiễu hơn. Không cách nào thay được việc sửa đèn và máy chụp.

## Đề xuất cho trạm

Đổi sang `v2-mau`, giữ ngưỡng 0,25. Lý do: nó sót ít lỗi hơn B1 khoảng 3 lần, còn báo nhầm thêm chỉ khoảng 1 trong 100 bảng
và ở độ tin cậy thấp, tức là rơi vào mức cần người xem chứ không phải mức LỖI. Bỏ sót đắt hơn xem thêm một bảng.
Đổi lại, mỗi bảng mất khoảng 1,3 giây thay vì 0,4 giây khi chạy bằng CPU. Băng chuyền giả lập đang để 3 giây một bảng nên vẫn kịp.

### Chưa chắc

- "Chạm" chỉ cần giao nhau 1 pixel. Precision và recall: chưa đo.
- Ảnh tốt giả lập được làm từ chính ảnh mẫu, nên B1 và hai bản `-mau` có lợi thế. Ảnh tốt chụp thật có thể cho kết quả xấu hơn.
- Các ảnh này cũng nằm trong tập val dùng để chọn epoch, nên điểm của các model YOLO có thể hơi đẹp. Tập test chưa đụng tới.
- 240 bảng ghép từ 200 ảnh mẫu, nên các bảng không hoàn toàn độc lập và khoảng 95% ở trên hơi hẹp.
- Thời gian đo trên máy chủ dùng chung, chỉ nên so giữa các dòng trong cùng bảng.
