# Danh mục lỗi

Dùng khi gán nhãn và khi QC xem bảng. Mỗi loại có 4 ví dụ lấy từ tập train, hàng trên là bảng tốt cùng loại, hàng dưới là
bảng lỗi. Ảnh tạo bằng `python scripts/make_defect_examples.py`.

Dấu hiệu nhận ra và chỗ dễ nhầm nằm trong `configs/defect_catalog.json`, trang gán nhãn đọc từ đó.
Tên tiếng Trung, phiên âm và nguồn: [defect-glossary.md](../defect-glossary.md).

Loại lỗi mới mà nhà máy tự đặt tên thì nên định nghĩa bằng câu trả lời cho bốn câu này:

1. So với bảng tốt thì thêm, mất, hay biến dạng cái gì?
2. Nó nằm ở linh kiện, mối hàn, chân cắm hay mặt bảng?
3. Nhỏ tới mức nào thì vẫn chấp nhận được?
4. Nếu chỉ được hỏi một câu để phân biệt với loại dễ nhầm nhất thì hỏi gì?

## 1. missing: thiếu linh kiện (漏件)

![missing](missing.jpg)

## 2. solder: thiếc thừa, dính chân (多锡/连锡)

![solder](solder.jpg)

## 3. bent: cong chân, bẻ lệch (脚歪)

![bent](bent.jpg)

## 4. scratch: xước (刮伤)

![scratch](scratch.jpg)

## 5. extra: vật lạ (异物)

![extra](extra.jpg)

## 6. damage: linh kiện hỏng (损件)

![damage](damage.jpg)
