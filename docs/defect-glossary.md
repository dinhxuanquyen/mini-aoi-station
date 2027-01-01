# Thuật ngữ lỗi bảng mạch: Anh, Việt, Trung

## 6 loại lỗi đường mạch model đang dùng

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

## Lỗi bề mặt thường gặp (chưa có dữ liệu, model chưa nhận ra)

Bốn lỗi dưới đây xuất hiện sau khi bảng mạch được phủ lớp chống hàn và mạ bề mặt. DeepPCB chỉ có lỗi đường đồng,
nên dự án **chưa có ảnh để train hay đo**, và trạm kiểm tra không báo các lỗi này. Phần này chỉ để tham khảo.

| Tiếng Anh | Tiếng Việt | Tiếng Trung | Phiên âm | Nhìn thấy gì | Hậu quả | Nguồn |
|---|---|---|---|---|---|---|
| exposed copper | lộ đồng | 露铜 | lùtóng | màu đồng hiện ra ở chỗ phải được phủ hoặc mạ | đồng bị oxy hóa, ăn mòn; thiếc hàn dễ tràn gây chập | tên [1] [5], hậu quả [7] [8] |
| solder mask peeling | bong lớp phủ chống hàn | 阻焊脱落 | zǔhàn tuōluò | lớp phủ (thường màu xanh) bong hoặc tróc, hở bên dưới | lộ đồng, dễ chập khi hàn, giảm tuổi thọ bảng | tên [5], hậu quả [8] |
| exposed nickel | lộ niken | 露镍 | lùniè | lớp vàng thiếu hoặc mòn, thấy lớp niken xám bạc | điện trở tiếp xúc tăng, bề mặt bị oxy hóa, kết nối chập chờn | tên [5], hậu quả [9] |
| missing plating on gold fingers | chân tiếp xúc chưa mạ | 金手指漏镀 | jīnshǒuzhǐ lòudù | chân cắm ở mép bảng thiếu lớp mạ, khác màu chân bên cạnh | tiếp xúc kém (suy ra từ [9], chưa có nguồn nói riêng) | 金手指 [5], 漏镀 [10] |

- **Lớp phủ chống hàn**: tiếng Anh là solder mask hoặc solder resist, có nơi viết tắt PSR (photo solder resist).
  Mục lục tiếng Trung của IPC-A-600M [6] gọi lỗi bong là 剥落 hoặc 剥离 (mục 2.9.5).
- **Chân tiếp xúc** ở mép bảng gọi là 金手指, nghĩa đen là "ngón tay vàng". Cụm 金手指漏镀 do dự án ghép từ hai từ
  có trong nguồn.
- Mức chấp nhận tùy vị trí và tiêu chuẩn của khách. Ví dụ, nguồn [5] không cho lộ đồng hay lộ niken ở chân tiếp xúc.

Muốn model nhận ra các lỗi này thì phải có ảnh đã gán nhãn từ công đoạn sau khi phủ và mạ, rồi train và đo lại.

## Nguồn

Xem ngày 2027-01-01.

1. [T/CPCA, 电子电路检测方法：外观和尺寸检验方法](https://www.ttbz.org.cn/upload/1/cms/content/20260622/2068961552015646720.pdf),
   mục 5.1.3 về kiểm tra quang học tự động (AOI). Đây là bản dự thảo lấy ý kiến, chưa phải bản ban hành.
2. [Alibaba Cloud: bộ dữ liệu lỗi bề mặt PCB, 6 lớp](https://developer.aliyun.com/article/1750102).
3. [Bài báo 基于改进YOLOv3的印刷电路板缺陷检测算法, bảng 4](https://www.zjujournals.com/eng/article/2023/1008-973X/202304011/Table4.html).
4. [CSDN: giới thiệu DeepPCB](https://aicoding.csdn.net/6a69d5ef662f9a54cb95eddc.html).
5. [NOD: tiêu chuẩn kiểm tra chất lượng bảng mạch](https://www.nodpcba.com/news/348-cn.html), mục 7, 10 và 13.
   Đây là tiêu chuẩn một nhà sản xuất công bố.
6. [IPC-A-600M, mục lục tiếng Trung](https://www.electronics.org/TOC/IPC-A-600M-CN-TOC.pdf).
7. [JLCPCB: vai trò của lớp phủ chống hàn](https://jlcpcb.com/blog/solder-mask-on-pcbs-protection-assembly-reliability).
8. [ALLPCB: lớp phủ chống hàn bị bong](https://www.allpcb.com/allelectrohub/troubleshooting-solder-mask-peeling-chipping-issue-on-pcb).
9. [JLCPCB: mạ vàng cứng](https://jlcpcb.com/blog/hard-gold-pcb-finish).
10. [Bài viết về lỗi mạ niken vàng hóa học](https://blog.sina.com.cn/s/blog_794f5ec80102xj11.html), mục 漏镀.

Chưa có người bản ngữ trong ngành đọc lại các bảng này.
