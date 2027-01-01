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

Các lỗi dưới đây gặp ở bảng mạch đã phủ lớp chống hàn và mạ bề mặt. DeepPCB chỉ có lỗi đường đồng, nên dự án
**chưa có ảnh để train hay đo**, và trạm kiểm tra không báo các lỗi này. Phần này chỉ để tham khảo.

![Mười hai lỗi bề mặt, hình vẽ minh họa: trái là bình thường, phải là có lỗi](images/surface-defects.png)

Đây là **hình vẽ bằng code, không phải ảnh thật**, tạo bằng `python scripts/draw_surface_defects.py`. Ảnh thật xem ở
mục "Ảnh thật và bộ ảnh công khai" bên dưới.

| Số | Tiếng Anh | Tiếng Việt | Tiếng Trung | Phiên âm | Nhìn thấy gì | Hậu quả | Nguồn |
|---|---|---|---|---|---|---|---|
| 1 | exposed copper | lộ đồng | 露铜 | lùtóng | màu đồng hiện ra ở chỗ phải được phủ hoặc mạ | đồng bị oxy hóa, ăn mòn; thiếc hàn dễ tràn gây chập | tên [1] [5], hậu quả [7] [8] |
| 2 | solder mask peeling | bong lớp phủ chống hàn | 阻焊脱落 | zǔhàn tuōluò | lớp phủ (thường màu xanh) bong hoặc tróc, hở bên dưới | lộ đồng, dễ chập khi hàn, giảm tuổi thọ bảng | tên [5], hậu quả [8] |
| 3 | exposed nickel | lộ niken | 露镍 | lùniè | lớp vàng thiếu hoặc mòn, thấy lớp niken xám bạc | điện trở tiếp xúc tăng, bề mặt bị oxy hóa, kết nối chập chờn | tên [5], hậu quả [9] |
| 4 | missing plating on gold fingers | chân tiếp xúc chưa mạ | 金手指漏镀 | jīnshǒuzhǐ lòudù | chân cắm ở mép bảng thiếu lớp mạ, khác màu chân bên cạnh | tiếp xúc kém (suy ra từ [9], chưa có nguồn nói riêng) | 金手指 [5], 漏镀 [10] |
| 5 | skip coverage | phủ sót | 跳印 | tiàoyìn | lớp phủ thiếu dọc theo mép đường mạch, không phải bị bong | lộ đồng, hậu quả như dòng 1 (suy ra) | tên [6] mục 2.9.1 |
| 6 | blister | phồng rộp lớp phủ | 阻焊起泡 | zǔhàn qǐpào | bọng nổi lên dưới lớp phủ | lớp phủ dễ bong, sau đó như dòng 2 (suy ra) | tên [5] [6] mục 2.9.4 |
| 7 | scratch | xước | 刮伤 | guāshāng | vệt dài, mảnh, có hướng | xước vào đường đồng thì kết nối kém hoặc đứt, bảng kém bền | tên [5], hậu quả [11] |
| 8 | oxidation | oxy hóa | 氧化 | yǎnghuà | bề mặt kim loại xỉn, đổi màu nâu hoặc đen | thiếc không bám, điện trở tiếp xúc tăng | tên [5], hậu quả [12] |
| 9 | contamination | bẩn bề mặt | 污染 | wūrǎn | vết dầu, vân tay, cặn keo, thường mờ và nhạt | chân tiếp xúc nhanh bị xỉn và ăn mòn | tên [5], hậu quả [13] |
| 10 | foreign material | dị vật | 异物 | yìwù | sợi, bụi, mẩu lạ nằm trên bảng hoặc kẹt trong lớp phủ | có thể gây chập, cản kết nối hoặc nhiễu tín hiệu | tên [5], hậu quả [11] |
| 11 | dent | vết lõm | 压痕 | yāhén | chỗ lõm trên bề mặt kim loại, phản sáng khác xung quanh | tiếp xúc không đều (suy ra, chưa có nguồn nói riêng) | tên [5] |
| 12 | double or blurred legend | chữ in bị bóng đôi hoặc mờ | 字符重影 | zìfú chóngyǐng | chữ trắng trên bảng bị nhòe, lặp bóng, khó đọc | lắp nhầm linh kiện hoặc sai chiều | tên [5], hậu quả [14] |

- **Lớp phủ chống hàn**: tiếng Anh là solder mask hoặc solder resist, có nơi viết tắt PSR (photo solder resist).
  Mục lục tiếng Trung của IPC-A-600M [6] gọi lỗi bong là 剥落 hoặc 剥离 (mục 2.9.5).
- **Chân tiếp xúc** ở mép bảng gọi là 金手指, nghĩa đen là "ngón tay vàng". Cụm 金手指漏镀 do dự án ghép từ hai từ
  có trong nguồn.
- Mức chấp nhận tùy vị trí và tiêu chuẩn của khách. Ví dụ, nguồn [5] không cho lộ đồng hay lộ niken ở chân tiếp xúc.
- **Lộ đồng, phủ sót và bong lớp phủ** dễ nhầm vì đều thấy màu đồng. Phủ sót là in thiếu từ đầu, bong là lớp phủ đã có
  rồi tróc ra, còn lộ đồng là tên chung cho chỗ đồng bị hở.
- **字符重影**: nguồn [5] viết "字符不可有重影" (chữ in không được có bóng đôi), dự án rút gọn thành tên lỗi.

### Ảnh thật và bộ ảnh công khai

Dự án chưa tải và chưa dùng các ảnh này. Chưa tìm thấy bộ ảnh công khai nào có nhãn cho lộ đồng, bong lớp phủ,
lộ niken hay chân tiếp xúc chưa mạ.

| Nguồn | Có lỗi bề mặt nào | Công đoạn | Giấy phép |
|---|---|---|---|
| [PCB-IND](https://pmc.ncbi.nlm.nih.gov/articles/PMC13619565), 4.789 ảnh có nhãn, xem hình 3 | xước, vết bẩn hoặc oxy hóa (gộp một lớp) | sau khi ăn mòn đồng lớp ngoài | bộ ảnh CC BY 4.0, bài báo CC BY-NC-ND 4.0 |
| [DsPCBSD+](https://pmc.ncbi.nlm.nih.gov/articles/PMC11263390/), 10.259 ảnh có nhãn, xem hình 5 | xước đường đồng, dị vật trên đồng, dị vật trên nền | sau khi ăn mòn đồng, chưa phủ | bài báo CC BY 4.0, chưa thấy ghi riêng cho bộ ảnh |
| [Bài báo về chân tiếp xúc mạ vàng](https://www.mdpi.com/2079-9292/13/6/1090), xem hình 2 | lõm, xước, dị vật trên chân tiếp xúc | chân tiếp xúc đã mạ | bài báo Creative Commons BY, chưa rõ có công khai bộ ảnh không |

Muốn model nhận ra các lỗi này thì phải có ảnh đã gán nhãn từ công đoạn sau khi phủ và mạ, rồi train và đo lại.

## Nguồn

Xem ngày 2027-01-01.

1. [T/CPCA, 电子电路检测方法：外观和尺寸检验方法](https://www.ttbz.org.cn/upload/1/cms/content/20260622/2068961552015646720.pdf),
   mục 5.1.3 về kiểm tra quang học tự động (AOI). Đây là bản dự thảo lấy ý kiến, chưa phải bản ban hành.
2. [Alibaba Cloud: bộ dữ liệu lỗi bề mặt PCB, 6 lớp](https://developer.aliyun.com/article/1750102).
3. [Bài báo 基于改进YOLOv3的印刷电路板缺陷检测算法, bảng 4](https://www.zjujournals.com/eng/article/2023/1008-973X/202304011/Table4.html).
4. [CSDN: giới thiệu DeepPCB](https://aicoding.csdn.net/6a69d5ef662f9a54cb95eddc.html).
5. [NOD: tiêu chuẩn kiểm tra chất lượng bảng mạch](https://www.nodpcba.com/news/348-cn.html), mục 7 đến 13.
   Đây là tiêu chuẩn một nhà sản xuất công bố.
6. [IPC-A-600M, mục lục tiếng Trung](https://www.electronics.org/TOC/IPC-A-600M-CN-TOC.pdf).
7. [JLCPCB: vai trò của lớp phủ chống hàn](https://jlcpcb.com/blog/solder-mask-on-pcbs-protection-assembly-reliability).
8. [ALLPCB: lớp phủ chống hàn bị bong](https://www.allpcb.com/allelectrohub/troubleshooting-solder-mask-peeling-chipping-issue-on-pcb).
9. [JLCPCB: mạ vàng cứng](https://jlcpcb.com/blog/hard-gold-pcb-finish).
10. [Bài viết về lỗi mạ niken vàng hóa học](https://blog.sina.com.cn/s/blog_794f5ec80102xj11.html), mục 漏镀.
11. [DsPCBSD+, bài báo Scientific Data 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11263390/).
12. [JLCPCB: oxy hóa đồng trên bảng mạch](https://jlcpcb.com/hk/blog/copper-oxidation-in-pcb).
13. [ALLPCB: ăn mòn chân tiếp xúc mạ vàng](https://www.allpcb.com/allelectrohub/pcb-gold-finger-corrosion-understanding-the-causes-and-implementing-effective-prevention-strategies).
14. [ALLPCB: lỗi chữ in trên bảng mạch](https://www.allpcb.com/allelectrohub/troubleshooting-common-pcb-legend-printing-defects-a-practical-guide).

Chưa có người bản ngữ trong ngành đọc lại các bảng này.
