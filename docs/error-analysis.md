# Phân tích ảnh sai (Bước 3)

```powershell
python scripts/pick_errors.py --name v0-cpu
```

Script lấy 20 ảnh val có nhiều chỗ sai nhất, vẽ vào `reports/step3/<model>/` và lập `phieu_nguyen_nhan.csv`.
Ảnh trái là mẫu, ảnh phải là ảnh kiểm tra. Xanh: bỏ sót. Đỏ: báo nhầm. Cam: đúng chỗ nhưng sai loại.
Số trên khung là cột "số" trong phiếu.

"Sai" ở đây theo luật chạm (giao nhau ít nhất 1 pixel), nên khung lệch nhiều mà vẫn chạm thì không hiện ra.

## Bài của Quyền

Mở phiếu bằng Excel, điền cột "nguyên nhân" cho từng dòng. Tự đặt tên nhóm, nên có 4 đến 6 nhóm. Gợi ý câu hỏi:

- Nhìn ảnh mẫu bên cạnh, chính bạn có thấy lỗi không? Nhãn gốc có đúng không?
- Lỗi này to hay nhỏ, nằm ở mép ảnh hay giữa ảnh?
- Loại lỗi, nhóm bảng mạch nào xuất hiện nhiều trong phiếu?
- Model chưa từng thấy kiểu bảng này, hay đã thấy mà vẫn sai?

Sau đó đếm từng nhóm, chọn **một** nhóm để sửa và viết một câu dự đoán: "nếu làm X thì số Y sẽ giảm".
Mỗi lần chỉ đổi một thứ, nếu không thì không biết cái gì đã giúp.
