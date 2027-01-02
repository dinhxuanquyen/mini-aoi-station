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
2. `python scripts/build_retrain_set.py --name vong1` ghép các ảnh đó vào tập train.
3. `python scripts/train_yolo.py --name v2 --data data/retrain/vong1/data.yaml` train model mới.
4. Trang Model tự thấy `models/v2.pt`. Bấm Đo cho cả hai model, rồi so theo từng loại lỗi.
5. Đưa vào dùng, kèm lý do. Nếu có chuyện thì bấm Quay về bản trước.

Trong Docker, model chỉ hiện sau khi file nằm trong thư mục `models/` trên máy.

## Giữ cho phép so công bằng

- Ảnh đo là các ảnh val không chạy qua trạm. Script ghép dữ liệu dừng lại nếu một ảnh trong số này, hoặc của tập test,
  lọt vào train. Nó kiểm tra cả tên lẫn nội dung file.
- Hai lần đo khác bộ ảnh hoặc khác ngưỡng thì màn hình từ chối so.
- Bộ train lại chọn epoch tốt nhất trên đúng bộ ảnh dùng để so, nên điểm có thể hơi đẹp. Điểm đáng tin nhất vẫn là tập test, chấm một lần cuối.
- Model không được đưa vào dùng khi chưa đo. Bảng cũ luôn giữ tên model đã kiểm tra nó.

## So mấy model đã có

Xem [results.md](results.md).
