# So các cách kiểm tra trên tập test

1762 ảnh, ngưỡng 0.25. Khớp khi IoU > 0,33, chỉ chấm vị trí.

| Cách | Precision | Recall | Ảnh lỗi bắt được | Ảnh tốt bị báo | Tấm 8 mạch tốt bị giữ | Thời gian |
|---|---|---|---|---|---|---|
| B1 so bảng tốt | 28,9% | 36,1% | 122 / 156 | 80 / 1606 | 32,8% | 47 ms |
| B2 YOLO `v2-960` | 82,9% | 53,8% | 126 / 156 | 9 / 1606 | 5,0% | 35 ms |
| Cả hai | 30,9% | 58,7% | 141 / 156 | 89 / 1606 | 36,7% | 78 ms |

Nhãn không có khung nào chạm vào, theo loại lỗi. Hai cột cuối chấm YOLO cả vị trí lẫn loại.

| Loại | Số nhãn | B1 sót | B2 sót | Cả hai sót | B2 precision | B2 recall |
|---|---|---|---|---|---|---|
| thiếu linh kiện | 67 | 33 | 20 | 18 | 92,0% | 68,7% |
| thiếc thừa, dính chân | 110 | 56 | 49 | 43 | 80,3% | 51,8% |
| cong chân, bẻ lệch | 36 | 8 | 6 | 4 | 100,0% | 69,4% |
| xước | 48 | 34 | 26 | 24 | 72,7% | 33,3% |
| vật lạ | 11 | 1 | 5 | 1 | 30,8% | 36,4% |
| linh kiện hỏng | 16 | 4 | 9 | 3 | 83,3% | 31,2% |

Ảnh lỗi bắt được: có ít nhất một khung chạm nhãn. Thời gian là trung vị mỗi ảnh, không tính đọc file.
Tấm 8 mạch: bốc ngẫu nhiên 4000 tấm từ các ảnh tốt cùng loại, chỉ cần một mạch bị báo là giữ cả tấm.
