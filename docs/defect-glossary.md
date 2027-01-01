# Thuật ngữ 6 loại lỗi: Anh, Việt, Trung

Tên dùng trong code nằm ở `src/aoi/data/defect_names.py`. Chữ Trung là chữ giản thể.

| Mã | DeepPCB | Tiếng Việt | Tiếng Trung | Phiên âm | Nhìn thấy gì | Nguồn tên tiếng Trung |
|---|---|---|---|---|---|---|
| 1 | open | đứt mạch | 开路 | kāilù | đường đồng bị ngắt | [1] [2] [3] |
| 2 | short | chập mạch | 短路 | duǎnlù | hai đường đồng dính nhau | [1] [2] [3] |
| 3 | mousebite | chuột cắn | 鼠咬 | shǔyǎo | mép đường đồng bị khuyết | [2] [4] |
| 4 | spur | gai đồng | 毛刺 | máocì | mẩu đồng nhọn dính vào đường mạch | [2] [3] [4] |
| 5 | copper | đồng thừa | 残铜 | cántóng | mẩu đồng nằm riêng, không dính đường mạch | [1] |
| 6 | pin-hole | lỗ kim | 针孔 | zhēnkǒng | lỗ nhỏ thủng trong vùng đồng | [1] [4] |

![Sáu loại lỗi, ảnh mẫu bên trái và ảnh kiểm tra bên phải](../reports/step1/6_loai_loi.png)

## Chỗ các nguồn gọi khác nhau

- **mousebite**: bản dự thảo tiêu chuẩn [1] và bài báo [3] dùng 缺口 (quēkǒu, vết khuyết). 鼠咬 là dịch sát chữ
  "mouse bite", hay gặp trong tài liệu về bộ dữ liệu ảnh. Dự án dùng 鼠咬 để khớp với tên lớp của DeepPCB.
- **copper**: dự án dùng 残铜 theo [1]. Nguồn khác gọi là 铜渣 [3], 伪铜 [2] hoặc 虚假铜 [4].
- **spur**: trong [1], 毛刺 nằm trong danh sách lỗi của lỗ khoan và lớp mạ, không phải lỗi đường mạch.
  Khi trao đổi nên nói rõ là gai ở mép đường mạch, hoặc chỉ vào ảnh.

## Nguồn

Xem ngày 2027-01-01.

1. [T/CPCA, 电子电路检测方法：外观和尺寸检验方法](https://www.ttbz.org.cn/upload/1/cms/content/20260622/2068961552015646720.pdf),
   mục 5.1.3 về kiểm tra quang học tự động (AOI). Đây là bản dự thảo lấy ý kiến, chưa phải bản ban hành.
2. [Alibaba Cloud: bộ dữ liệu lỗi bề mặt PCB, 6 lớp](https://developer.aliyun.com/article/1750102).
3. [Bài báo 基于改进YOLOv3的印刷电路板缺陷检测算法, bảng 4](https://www.zjujournals.com/eng/article/2023/1008-973X/202304011/Table4.html).
4. [CSDN: giới thiệu DeepPCB](https://aicoding.csdn.net/6a69d5ef662f9a54cb95eddc.html).

Chưa có người bản ngữ trong ngành đọc lại bảng này.
