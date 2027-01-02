# Kết quả: B1 và YOLO

Đo ngày 02/01/2027, mọi thời gian đo bằng CPU 4 nhân. Khớp khi IoU > 0,33 và chỉ chấm vị trí, vì B1 không biết loại lỗi.
Chạy lại bằng `scripts/compare_methods.py`, xem [training.md](training.md).

## Chấm lần cuối trên tập test

1.606 ảnh tốt và 156 ảnh lỗi. Model `v2-960` và ngưỡng 0,25 được chốt trên val trước, tập test chỉ chạy một lần.

| Cách | Precision | Recall | Ảnh lỗi bắt được | Ảnh tốt bị báo | Tấm 8 mạch tốt bị giữ | Mỗi ảnh |
|---|---|---|---|---|---|---|
| B1 so với bảng tốt | 28,9% | 36,1% | 122 / 156 | 80 / 1606 | 32,8% | 47 ms |
| YOLO `v2-960` | 82,9% | 53,8% | 126 / 156 | 9 / 1606 | 5,0% | 35 ms |
| Dùng cả hai | 30,9% | 58,7% | 141 / 156 | 89 / 1606 | 36,7% | 78 ms |

- **YOLO tốt hơn rõ ở chỗ báo nhầm.** Số ảnh lỗi bắt được thì gần bằng nhau.
- **Hai cách sót hai kiểu lỗi khác nhau.** Dùng cả hai thì ảnh lỗi bị sót giảm từ 30 xuống 15, đổi lại hơn một phần ba số tấm tốt phải có người xem lại.
- **Chưa đủ tốt để thay người.** YOLO vẫn cho qua 30 trên 156 ảnh lỗi.
- "Tấm 8 mạch bị giữ" là tính toán: bốc ngẫu nhiên 4.000 tấm từ các ảnh tốt cùng loại, một mạch bị báo là giữ cả tấm. Báo nhầm 5% mỗi ảnh nghe nhỏ,
  nhưng đủ để giữ lại một phần ba số tấm.

Theo loại lỗi, trên tập test. "Sót" là nhãn không có khung nào chạm vào. Hai cột cuối chấm YOLO cả vị trí lẫn loại.

| Loại | Số nhãn | B1 sót | YOLO sót | Cả hai sót | YOLO precision | YOLO recall |
|---|---|---|---|---|---|---|
| thiếu linh kiện | 67 | 33 | 20 | 18 | 92,0% | 68,7% |
| thiếc thừa, dính chân | 110 | 56 | 49 | 43 | 80,3% | 51,8% |
| cong chân, bẻ lệch | 36 | 8 | 6 | 4 | 100,0% | 69,4% |
| xước | 48 | 34 | 26 | 24 | 72,7% | 33,3% |
| vật lạ | 11 | 1 | 5 | 1 | 30,8% | 36,4% |
| linh kiện hỏng | 16 | 4 | 9 | 3 | 83,3% | 31,2% |

Vật lạ và linh kiện hỏng là hai loại YOLO kém B1. Chúng chỉ có 18 và 10 khung để học, trong khi B1 không cần ảnh lỗi nào: thứ gì khác bảng tốt là nó báo.

## Chọn model và ngưỡng trên val

580 ảnh tốt, 54 ảnh lỗi, ngưỡng 0,25.

| Bản | Ảnh đưa vào | Epoch | Train bằng CPU | Precision | Recall | Ảnh lỗi bắt được | Ảnh tốt bị báo |
|---|---|---|---|---|---|---|---|
| B1 | không train | | | 36,4% | 36,4% | 47 / 54 | 20 / 580 |
| `v1-640` | thu về 640 | 80 | 70 phút | 82,3% | 46,4% | 46 / 54 | 4 / 580 |
| `v2-960` | thu về 960 | 50 | 83 phút | 75,3% | 50,0% | 47 / 54 | 3 / 580 |

Chọn `v2-960` vì bắt được nhiều hơn một ảnh lỗi và báo nhầm ít hơn một ảnh. Chênh lệch nhỏ tới mức có thể do may rủi.

Ngưỡng của `v2-960`:

| Ngưỡng | Precision | Recall | Ảnh lỗi bắt được | Ảnh tốt bị báo |
|---|---|---|---|---|
| 0,10 | 52,5% | 57,3% | 50 / 54 | 15 / 580 |
| **0,25** | 75,3% | 50,0% | 47 / 54 | 3 / 580 |
| 0,40 | 80,3% | 44,5% | 43 / 54 | 2 / 580 |
| 0,60 | 83,3% | 36,4% | 35 / 54 | 2 / 580 |

Trên 0,25 thì lỗi lọt thêm mà báo nhầm gần như không giảm. Dưới 0,25 thì bắt thêm được vài ảnh, đổi lại báo nhầm tăng gấp năm. Xưởng nào sợ lọt lỗi hơn
sợ xem thêm thì nên đặt 0,10. Trên trạm, khung từ 0,25 là CẦN KIỂM TRA, từ 0,60 mới là LỖI.

## YOLO sai ở đâu

`python scripts/pick_errors.py --name v1-640 --conf 0.25` lọc 20 ảnh val sai nhiều nhất và lập phiếu để xếp nguyên nhân.

![Sáu ảnh YOLO làm sai: xanh là bỏ sót, đỏ là báo nhầm](images/anh-sai-yolo.jpg)

**Lỗi nhỏ bị sót gần hết.** Nhãn không có khung nào chạm vào, theo cạnh ngắn của khung trên ảnh gốc:

| Cạnh ngắn | `v1-640`, val | `v2-960`, val | `v2-960`, test |
|---|---|---|---|
| dưới 20 pixel | 27 / 30 | 24 / 30 | 54 / 64 |
| 20 đến 40 pixel | 16 / 25 | 15 / 25 | 36 / 69 |
| từ 40 pixel | 8 / 55 | 8 / 55 | 25 / 155 |

Ảnh rộng khoảng 1.400 pixel, thu về 640 thì lỗi 20 pixel chỉ còn 9 pixel. Vì vậy lần train thứ hai đưa ảnh vào ở cỡ 960.
Dự đoán là số lỗi nhỏ bị sót sẽ giảm nhiều. Thực tế chỉ giảm từ 27 xuống 24, nên **độ phân giải không phải nguyên nhân chính**, hoặc 960 vẫn chưa đủ.
Lần hai cũng train ít epoch hơn, nên hai lần không chỉ khác nhau ở cỡ ảnh. Việc đáng thử tiếp: cắt ảnh sát mạch trước khi đưa vào, và thêm ảnh lỗi nhỏ.

**Ba lần báo nhầm của `v1-640` trên pcb1 đều nằm ở vỏ thạch anh bằng kim loại**, chỗ hay lóa sáng.

**`v2-960` có lần báo nhầm một mảnh vụn nằm trên mặt bàn, ngoài bảng mạch** (ảnh `pcb2_good_0142`, 34%). YOLO chưa biết đâu là mạch, đâu là nền.
Việc đáng thử: bỏ các khung nằm ngoài bảng mạch.

**Một lần "báo nhầm" mà máy đúng.** Ở ảnh `pcb4_bad_010`, máy báo thiếu linh kiện với độ tin cậy 83% và bị tính là sai. Mở ảnh ra thì điện trở 102 mất thật,
bộ dữ liệu quên đánh dấu. Bên trái là bảng tốt, bên phải là ảnh đó:

![Điện trở bên trái đã mất nhưng nhãn gốc không ghi](images/nhan-goc-thieu.jpg)

Nhãn gốc được giữ nguyên, không sửa cho khớp với máy. Precision thật vì thế có thể cao hơn số trong bảng một chút.

## Khi trạm gặp sự cố

49 ảnh tốt và 17 ảnh lỗi của phần đóng vai hàng sản xuất, ngưỡng 0,25, sự cố do máy tính tạo ra.
Mỗi ô ghi: ảnh tốt bị báo / ảnh lỗi bị báo.

| Sự cố | B1 | YOLO `v2-960` |
|---|---|---|
| Bình thường | 2 / 16 | 0 / 15 |
| Đèn yếu, góc tối nhất mất 30% sáng | 0 / 12 | 0 / 15 |
| Mất 45% | 7 / 11 | 0 / 15 |
| Mất 58% | 28 / 14 | 0 / 15 |
| Nhiễu hạt mức 25 | 7 / 17 | 16 / 8 |
| Nhiễu hạt mức 42 | 7 / 9, không căn được 32 ảnh | **0 / 0** |
| Chụp lệch 180 pixel | 1 / 17 | 0 / 16 |
| Chụp lệch 450 pixel | 36 / 17 | 1 / 11 |

- YOLO chịu đèn yếu và chụp lệch tốt hơn hẳn B1.
- **Nhiễu nặng thì YOLO im lặng hoàn toàn**: cả 17 ảnh lỗi đều được cho qua, không có cảnh báo nào. B1 thì báo không căn được ảnh, và trạm chuyển sang CẦN KIỂM TRA.
  Công cụ kiểm tra chất lượng ảnh hiện cũng chưa đo được nhiễu. Trước khi dùng YOLO một mình thì phải thêm bước đo nhiễu.
- Đèn yếu làm B1 vừa báo nhầm nhiều vừa sót thêm lỗi thật.

## Chưa chắc

- Mỗi bản YOLO chỉ train một lần, một seed.
- Lỗi trong VisA được tạo bằng tay. Lỗi thật trong xưởng có thể nhỏ hơn và khó thấy hơn.
- Model chỉ học 4 loại mạch. Loại mạch thứ năm thì chưa có số nào.
- Val được dùng để chọn epoch, ngưỡng và chỉnh vùng soi của B1, nên số trên val hơi lạc quan. Số trên test mới dùng để kết luận.
