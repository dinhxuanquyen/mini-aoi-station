# Train B2 (YOLO) trên máy Windows có GPU

Làm theo thứ tự. Mỗi lệnh chạy trong PowerShell, tại thư mục gốc của repo, khi `.venv` đang bật và đã có dữ liệu theo [dataset.md](dataset.md).

## 1. Cài PyTorch bản GPU rồi cài Ultralytics

Trên Windows, `pip install torch` thường lấy bản chỉ chạy CPU. Vì vậy cài PyTorch trước:
vào [trang cài PyTorch](https://pytorch.org/get-started/locally/), chọn Stable, Windows, Pip, Python và bản CUDA mới nhất,
chép lệnh ở đó ra chạy. Sau đó:

```powershell
pip install -e ".[dev,train]"
python -c "import torch; print(torch.cuda.is_available())"
```

Phải in ra `True`. Nếu là `False`, máy đang dùng bản CPU hoặc driver NVIDIA quá cũ.

## 2. Đổi nhãn sang YOLO

```powershell
python scripts/prepare_yolo.py
```

Lấy mọi ảnh lỗi của train và val, kèm 180 ảnh tốt mỗi tập. Ảnh tốt có file nhãn rỗng, để model học rằng mạch bình thường thì không có gì phải khoanh.
Script đọc ngược lại từng nhãn và so với nhãn gốc, sai một ảnh là dừng.

## 3. Chạy thử, rồi train thật

```powershell
python scripts/train_yolo.py --smoke
python scripts/train_yolo.py --name v1
```

Cấu hình nằm ở `configs/train_yolo.yaml`. Thời gian train trên RTX 3060 Laptop: chưa đo.
Model lưu ở `models/v1.pt` (không commit). Đường học lưu ở `reports/b2/v1/`.

| Gặp lỗi | Thử |
|---|---|
| `CUDA out of memory` | giảm `batch` còn 8 |
| Đứng im khi bắt đầu epoch | đặt `workers: 0` |
| Máy tắt giữa chừng | chạy lại lệnh cũ, thêm `--resume` |

## 4. Đọc đường học

Mở `results.svg` trong `reports/b2/v1/` bằng trình duyệt:

- `train/box_loss` và `val/box_loss` cùng giảm là model đang học. Một bên giảm, một bên tăng là học vẹt.
- mAP đi ngang từ lâu thì train thêm cũng không giúp.

Loss là độ sai khi học. mAP là điểm tổng hợp do Ultralytics tính trên tập val, khác precision và recall trong bảng so sánh.

## 5. Chọn ngưỡng trên tập val, rồi so với B1

```powershell
python scripts/tune_b2.py --name v1
python scripts/compare_methods.py --name v1 --conf <ngưỡng>
python scripts/compare_methods.py --name v1 --conf <ngưỡng> --split test
```

Lệnh cuối chấm trên 1.762 ảnh test. Chỉ chạy khi đã chốt model và ngưỡng. Xem điểm test rồi quay lại chỉnh ngưỡng
thì điểm đó không còn nói lên điều gì về ảnh mới.

## Cách so cho công bằng

- Cùng ảnh, cùng hàm chấm, khớp khi IoU > 0,33, chỉ chấm vị trí vì B1 không biết loại lỗi.
- B1 chỉnh trên train. B2 học trên train, chọn epoch và ngưỡng trên val. Điểm val của B2 vì thế hơi lạc quan, điểm test mới là kết luận.
- B1 cần 300 ảnh tốt của đúng loại mạch, không cần ảnh lỗi. B2 cần ảnh lỗi đã khoanh. Bảng số không thể hiện điều này.
- Thời gian trong bảng đo bằng CPU cho cả hai.

Kết quả và phân tích ảnh sai: [results.md](results.md).
