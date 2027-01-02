# Dữ liệu kiểm linh kiện và mối hàn

Giai đoạn 2 của dự án chuyển từ bảng mạch trần sang mạch đã gắn linh kiện. Dữ liệu lấy từ 4 loại mạch trong bộ ảnh
[VisA](https://github.com/amazon-science/spot-diff) (Zou và cộng sự, 2022), giấy phép CC BY 4.0. Trạm kiểm tra chưa dùng dữ liệu này.

```powershell
python scripts/download_visa.py   # tải 1,9 GB, giữ lại phần mạch điện
python scripts/prepare_visa.py    # chia tập, xuất nhãn, đếm; khoảng 2 đến 3 phút
```

## 6 loại lỗi

![Sáu loại lỗi](images/assembly-defects.jpg)

| Mã | Tên trong code | Tiếng Việt | 中文 | Tên trong VisA |
|---|---|---|---|---|
| 1 | missing | thiếu linh kiện | 漏件 | missing |
| 2 | solder | thiếc thừa, dính chân | 多锡/连锡 | melt |
| 3 | bent | cong chân, bẻ lệch | 引脚弯曲 | bent |
| 4 | scratch | xước | 刮伤 | scratch |
| 5 | extra | vật lạ | 异物 | extra |
| 6 | damage | linh kiện hỏng | 元件损坏 | damage, burnt |

- VisA không định nghĩa `melt`. Nhìn ảnh thì đó là giọt thiếc đọng hoặc nối hai chân.
- `wrong place` (13 ảnh) và `dirt` (42 ảnh) không train, không chấm. Khung báo trúng hai loại này không bị tính là báo thừa.
- 漏件, 连锡 và 损坏 tra ở [bài về lỗi SMT](https://cloud.tencent.com/developer/news/213776); 刮伤, 异物 xem
  [defect-glossary.md](defect-glossary.md). 多锡 và 引脚弯曲 **chưa có nguồn**.
- Bộ ảnh **không có** thiếu thiếc, hàn nguội hay linh kiện dựng đứng. Lỗi được tạo bằng tay nên có thể rõ hơn lỗi trong xưởng.

## Chia tập

Số ảnh tốt / ảnh lỗi:

| Tập | pcb1 | pcb2 | pcb3 | pcb4 | Dùng để |
|---|---|---|---|---|---|
| train | 400/37 | 451/45 | 452/45 | 434/45 | học và chọn cấu hình |
| val | 134/12 | 150/15 | 150/15 | 146/14 | đo, chọn ngưỡng, so model |
| test | 402/40 | 400/40 | 402/40 | 402/40 | chấm một lần cuối, chưa đụng tới |
| dropped | 68/11 | 0/0 | 2/0 | 23/1 | bỏ vì quá giống ảnh test |

- Test giữ đúng cách chia của tác giả. Val là 1/4 phần train của tác giả. Kết quả chia nằm ở `configs/visa_split.csv`.
- **Ảnh chụp cùng một mạch.** VisA không cho biết ảnh nào chụp cùng một tấm. Mở ảnh ra thì có cặp trùng cả vết bẩn nhỏ,
  ví dụ `pcb1_bad_069` và `pcb1_bad_097`. Nếu một ảnh ở train, một ảnh ở test thì điểm test cao giả.
- Cách xử lý: căn ảnh, trừ đi ảnh trung bình của loại bảng, so phần còn lại. Cặp giống trên 0,85 phải ở chung một tập,
  ảnh giống ảnh test thì bỏ. Tìm được 307 cặp, gom thành 51 nhóm. Mức 0,85 chọn bằng mắt trên vài cặp, nên có thể còn sót.
- Cả 4 loại mạch có mặt ở mọi tập. Kết quả không nói được gì về loại mạch thứ năm.

Số khung theo loại và theo tập: [dataset_check.txt](../reports/assembly/step1/dataset_check.txt). Loại `extra` và `damage` rất ít ảnh
(val chỉ có 4 và 5 ảnh), nên số đo riêng hai loại này dao động mạnh.

## Nhãn

`scripts/prepare_visa.py` ghi `data/VisA/labels/<bảng>/<tên ảnh>.txt`, mỗi dòng `x1 y1 x2 y2 loại`, giống DeepPCB.
Vì vậy `yolo_format.py` dùng được cho cả hai bộ ảnh. Ảnh ở đây không vuông (ví dụ 1404 x 1070).

Cùng một mã trong ảnh vùng lỗi có nghĩa khác nhau tùy loại bảng: số 1 là `bent` ở pcb1 nhưng là `burnt` ở pcb4. Bảng đổi mã nằm ở `src/aoi/data/visa.py`.
