# Train B2 (YOLO) trên máy Windows có GPU

Làm theo thứ tự. Mỗi lệnh chạy trong PowerShell, tại thư mục gốc của repo, khi `.venv` đang bật.

## 0. Làm xong hai bài tự viết

`src/aoi/data/yolo_format.py` và `src/aoi/evaluation/metrics.py`. Chấm bằng:

```powershell
pytest tests/exercises
```

Chưa xong bài 1 thì không có nhãn để train. Chưa xong bài 2 thì không tính được precision, recall.
Các script bên dưới tự dừng và báo thiếu bài nào.

## 1. Cài PyTorch bản GPU rồi cài Ultralytics

Trên Windows, `pip install torch` thường lấy bản chỉ chạy CPU. Vì vậy cài PyTorch trước:
vào [trang cài PyTorch](https://pytorch.org/get-started/locally/), chọn Stable, Windows, Pip, Python và bản CUDA mới nhất,
chép lệnh ở đó ra chạy. Sau đó:

```powershell
pip install -e ".[dev,train]"
python -c "import torch; print(torch.cuda.is_available())"
```

Phải in ra `True`. Nếu là `False`, máy đang dùng bản CPU hoặc driver NVIDIA quá cũ.

## 2. Đổi nhãn và kiểm tra bằng mắt

```powershell
python scripts/prepare_yolo.py
```

Script đổi nhãn 800 ảnh train và 200 ảnh val, đọc ngược lại, so với nhãn gốc. Chỉ cần một ảnh sai là dừng.
Mở `reports/step2/nhan_yolo_ve_lai.png`: khung đỏ phải nằm giữa khung xanh.

## 3. Chạy thử, rồi train thật

```powershell
python scripts/train_yolo.py --smoke
python scripts/train_yolo.py --name v1
```

Cấu hình nằm ở `configs/train_yolo.yaml`. Thời gian train trên RTX 3060 Laptop: chưa đo.
Model lưu ở `models/v1.pt` (không commit). Đường học lưu ở `reports/step2/v1/`.

| Gặp lỗi | Thử |
|---|---|
| `CUDA out of memory` | giảm `batch` còn 8 |
| Đứng im khi bắt đầu epoch | đặt `workers: 0` |
| Máy tắt giữa chừng | chạy lại lệnh cũ, thêm `--resume` |

## 4. Đọc đường học

Mở ảnh `results.svg` trong `reports/step2/v1/` bằng trình duyệt, tự trả lời trước khi hỏi:

- `train/box_loss` và `val/box_loss` cùng giảm, hay một bên giảm một bên tăng?
- mAP còn tăng ở những epoch cuối, hay đã đi ngang từ lâu?
- Vậy model học thiếu, học vẹt, hay vừa đủ?

Loss là độ sai khi học. mAP là điểm tổng hợp do Ultralytics tính trên tập val, khác precision/recall trong bảng so sánh.

## 5. Chọn ngưỡng trên tập val

```powershell
python scripts/tune_b2.py --name v1
```

Ngưỡng thấp thì bắt được nhiều lỗi hơn nhưng báo nhầm nhiều hơn. Tự chọn một ngưỡng và ghi lý do.

## 6. So B1 với B2

```powershell
python scripts/compare_methods.py --name v1 --conf <ngưỡng>
python scripts/compare_methods.py --name v1 --conf <ngưỡng> --split test
```

Lệnh thứ hai chấm trên 500 ảnh test. Chỉ chạy khi đã chốt model và ngưỡng. Xem điểm test rồi quay lại chỉnh ngưỡng
thì điểm đó không còn nói lên điều gì về ảnh mới.

## Cách so cho công bằng

- Cùng ảnh, cùng hàm chấm, khớp khi IoU > 0,33, chỉ chấm vị trí vì B1 không biết loại lỗi.
- B1 chỉnh trên train. B2 học trên train, chọn epoch và ngưỡng trên val. Điểm val của B2 vì thế hơi lạc quan, điểm test mới là kết luận.
- B1 cần ảnh mẫu của đúng loại bảng, B2 thì không. Bảng số không thể hiện điều này.
- Đo thời gian B2 cả trên CPU lẫn GPU, vì B1 chỉ dùng CPU.
