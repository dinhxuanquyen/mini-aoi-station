# Danh mục lỗi

Dùng khi gán nhãn và khi QC xem bảng mạch. Mỗi loại có 4 ví dụ lấy từ tập train, hàng trên là ảnh mẫu, hàng dưới là
ảnh kiểm tra. Màu đen là đồng, màu trắng là nền. Ảnh tạo bằng `python scripts/make_defect_examples.py`.

Phần "Dấu hiệu nhận ra" và "Dễ nhầm với" do **Quyền viết** trong `configs/defect_catalog.json`, trang gán nhãn đọc từ đó.
Khi viết, hãy nhìn ảnh và trả lời:

1. Lỗi này thêm đồng hay mất đồng so với mẫu?
2. Nó nằm ở mép, ở giữa vùng đồng, hay ở nền trống?
3. Nó có làm đứt hoặc nối hai phần không?
4. Nếu chỉ được hỏi một câu để phân biệt với loại dễ nhầm nhất, bạn hỏi gì?

Tên tiếng Trung, phiên âm và nguồn: [defect-glossary.md](../defect-glossary.md).

## 1. open: đứt mạch (开路)

![open](open.png)

## 2. short: chập mạch (短路)

![short](short.png)

## 3. mousebite: chuột cắn (鼠咬)

![mousebite](mousebite.png)

## 4. spur: gai đồng (毛刺)

![spur](spur.png)

## 5. copper: đồng thừa (残铜)

![copper](copper.png)

## 6. pin-hole: lỗ kim (针孔)

![pin-hole](pin-hole.png)
