# Thuật ngữ lỗi bảng mạch: Anh, Việt, Trung

## 6 loại lỗi model đang dùng

Tên dùng trong code nằm ở `src/aoi/data/defect_names.py`. Chữ Trung là chữ giản thể.

| Mã | Tên trong code | Tiếng Việt | Tiếng Trung | Phiên âm | Nhìn thấy gì | Nguồn tên tiếng Trung |
|---|---|---|---|---|---|---|
| 1 | missing | thiếu linh kiện | 漏件 | lòujiàn | chỗ đáng lẽ có linh kiện bị trống | [2], còn gọi là 缺件 [1] |
| 2 | solder | thiếc thừa, dính chân | 多锡/连锡 | duōxī/liánxī | cục thiếc phủ lên linh kiện hoặc nối hai chân | 多锡 [1], 连锡 [2] |
| 3 | bent | cong chân, bẻ lệch | 脚歪 | jiǎowāi | chân kim loại nghiêng hoặc bắt chéo | [1], đi cùng 脚翘 (chân vênh) |
| 4 | scratch | xước | 刮伤 | guāshāng | vệt dài, mảnh | [4] |
| 5 | extra | vật lạ | 异物 | yìwù | thứ không có ở bảng tốt | [1] [4] |
| 6 | damage | linh kiện hỏng | 损件 | sǔnjiàn | linh kiện nứt, vỡ, cháy | [1] |

Ví dụ ảnh thật: [danh mục lỗi](defects/README.md).

- **连锡 và 短路**: nguồn [1] gọi hai chân dính thiếc là 短路 (chập mạch). 连锡 chỉ rõ là do thiếc nối nhau.
- **Linh kiện thừa**: nguồn [1] có tên riêng là 多件. Loại `extra` ở đây gồm cả linh kiện thừa lẫn mẩu giấy, mẩu nhựa.

## Lỗi hàn và gắn linh kiện chưa có dữ liệu

Gặp nhiều ở xưởng SMT nhưng VisA không có ảnh, nên model **không nhận ra được**.

| Tiếng Việt | Tiếng Trung | Phiên âm | Nhìn thấy gì | Nguồn |
|---|---|---|---|---|
| thiếu thiếc | 少锡 | shǎoxī | thiếc có nhưng không đủ | [1] |
| hở mối hàn | 空焊 | kōnghàn | chân linh kiện không có thiếc nối với bảng | [1] |
| hàn nguội | 冷焊 | lěnghàn | thiếc chưa chảy hết đã đông lại | [1] |
| dựng đứng | 立碑 | lìbēi | một đầu dính, đầu kia nhấc khỏi bảng | [1] |
| lệch vị trí | 位移 | wèiyí | linh kiện lệch khỏi chân hàn | [1] |
| sai linh kiện | 错件 | cuòjiàn | linh kiện gắn vào không đúng loại | [1] |
| ngược chiều | 反向 | fǎnxiàng | linh kiện có cực bị gắn ngược | [1] |

## Lỗi bề mặt thường gặp (chưa có dữ liệu, model chưa nhận ra)

Các lỗi dưới đây gặp ở bảng mạch đã phủ lớp chống hàn và mạ bề mặt. Trừ xước và vật lạ đã có ở bảng trên, dự án
**chưa có ảnh để train hay đo**, và trạm kiểm tra không báo các lỗi này. Phần này chỉ để tham khảo.

| Số | Tiếng Anh | Tiếng Việt | Tiếng Trung | Phiên âm | Nhìn thấy gì | Hậu quả | Nguồn |
|---|---|---|---|---|---|---|---|
| 1 | exposed copper | lộ đồng | 露铜 | lùtóng | màu đồng hiện ra ở chỗ phải được phủ hoặc mạ | đồng bị oxy hóa, ăn mòn; thiếc hàn dễ tràn gây chập | tên [3] [4], hậu quả [6] [7] |
| 2 | solder mask peeling | bong lớp phủ chống hàn | 阻焊脱落 | zǔhàn tuōluò | lớp phủ (thường màu xanh) bong hoặc tróc, hở bên dưới | lộ đồng, dễ chập khi hàn, giảm tuổi thọ bảng | tên [4], hậu quả [7] |
| 3 | exposed nickel | lộ niken | 露镍 | lùniè | lớp vàng thiếu hoặc mòn, thấy lớp niken xám bạc | điện trở tiếp xúc tăng, bề mặt bị oxy hóa, kết nối chập chờn | tên [4], hậu quả [8] |
| 4 | missing plating on gold fingers | chân tiếp xúc chưa mạ | 金手指漏镀 | jīnshǒuzhǐ lòudù | chân cắm ở mép bảng thiếu lớp mạ, khác màu chân bên cạnh | tiếp xúc kém (suy ra từ [8], chưa có nguồn nói riêng) | 金手指 [4], 漏镀 [9] |
| 5 | skip coverage | phủ sót | 跳印 | tiàoyìn | lớp phủ thiếu dọc theo mép đường mạch, không phải bị bong | lộ đồng, hậu quả như dòng 1 (suy ra) | tên [5] mục 2.9.1 |
| 6 | blister | phồng rộp lớp phủ | 阻焊起泡 | zǔhàn qǐpào | bọng nổi lên dưới lớp phủ | lớp phủ dễ bong, sau đó như dòng 2 (suy ra) | tên [4] [5] mục 2.9.4 |
| 7 | scratch | xước | 刮伤 | guāshāng | vệt dài, mảnh, có hướng | xước vào đường đồng thì kết nối kém hoặc đứt, bảng kém bền | tên [4], hậu quả [10] |
| 8 | oxidation | oxy hóa | 氧化 | yǎnghuà | bề mặt kim loại xỉn, đổi màu nâu hoặc đen | thiếc không bám, điện trở tiếp xúc tăng | tên [4], hậu quả [11] |
| 9 | contamination | bẩn bề mặt | 污染 | wūrǎn | vết dầu, vân tay, cặn keo, thường mờ và nhạt | chân tiếp xúc nhanh bị xỉn và ăn mòn | tên [4], hậu quả [12] |
| 10 | foreign material | dị vật | 异物 | yìwù | sợi, bụi, mẩu lạ nằm trên bảng hoặc kẹt trong lớp phủ | có thể gây chập, cản kết nối hoặc nhiễu tín hiệu | tên [4], hậu quả [10] |
| 11 | dent | vết lõm | 压痕 | yāhén | chỗ lõm trên bề mặt kim loại, phản sáng khác xung quanh | tiếp xúc không đều (suy ra, chưa có nguồn nói riêng) | tên [4] |
| 12 | double or blurred legend | chữ in bị bóng đôi hoặc mờ | 字符重影 | zìfú chóngyǐng | chữ trắng trên bảng bị nhòe, lặp bóng, khó đọc | lắp nhầm linh kiện hoặc sai chiều | tên [4], hậu quả [13] |

- **Lớp phủ chống hàn**: tiếng Anh là solder mask hoặc solder resist, có nơi viết tắt PSR (photo solder resist).
  Mục lục tiếng Trung của IPC-A-600M [5] gọi lỗi bong là 剥落 hoặc 剥离 (mục 2.9.5).
- **Chân tiếp xúc** ở mép bảng gọi là 金手指, nghĩa đen là "ngón tay vàng". Cụm 金手指漏镀 do dự án ghép từ hai từ
  có trong nguồn.
- Mức chấp nhận tùy vị trí và tiêu chuẩn của khách. Ví dụ, nguồn [4] không cho lộ đồng hay lộ niken ở chân tiếp xúc.
- **Lộ đồng, phủ sót và bong lớp phủ** dễ nhầm vì đều thấy màu đồng. Phủ sót là in thiếu từ đầu, bong là lớp phủ đã có
  rồi tróc ra, còn lộ đồng là tên chung cho chỗ đồng bị hở.
- **字符重影**: nguồn [4] viết "字符不可有重影" (chữ in không được có bóng đôi), dự án rút gọn thành tên lỗi.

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

Xem ngày 2027-01-01 và 2027-01-02.

1. [云恒制造: 27 lỗi SMT thường gặp](https://www.yhzz.com.cn/news/jszs/1631852831433555969.html). Bài của một nhà sản xuất.
2. [Tencent Cloud: bài về lỗi SMT](https://cloud.tencent.com/developer/news/213776).
3. [T/CPCA, 电子电路检测方法：外观和尺寸检验方法](https://www.ttbz.org.cn/upload/1/cms/content/20260622/2068961552015646720.pdf),
   mục 5.1.3 về kiểm tra quang học tự động (AOI). Đây là bản dự thảo lấy ý kiến, chưa phải bản ban hành.
4. [NOD: tiêu chuẩn kiểm tra chất lượng bảng mạch](https://www.nodpcba.com/news/348-cn.html), mục 7 đến 13.
   Đây là tiêu chuẩn một nhà sản xuất công bố.
5. [IPC-A-600M, mục lục tiếng Trung](https://www.electronics.org/TOC/IPC-A-600M-CN-TOC.pdf).
6. [JLCPCB: vai trò của lớp phủ chống hàn](https://jlcpcb.com/blog/solder-mask-on-pcbs-protection-assembly-reliability).
7. [ALLPCB: lớp phủ chống hàn bị bong](https://www.allpcb.com/allelectrohub/troubleshooting-solder-mask-peeling-chipping-issue-on-pcb).
8. [JLCPCB: mạ vàng cứng](https://jlcpcb.com/blog/hard-gold-pcb-finish).
9. [Bài viết về lỗi mạ niken vàng hóa học](https://blog.sina.com.cn/s/blog_794f5ec80102xj11.html), mục 漏镀.
10. [DsPCBSD+, bài báo Scientific Data 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11263390/).
11. [JLCPCB: oxy hóa đồng trên bảng mạch](https://jlcpcb.com/hk/blog/copper-oxidation-in-pcb).
12. [ALLPCB: ăn mòn chân tiếp xúc mạ vàng](https://www.allpcb.com/allelectrohub/pcb-gold-finger-corrosion-understanding-the-causes-and-implementing-effective-prevention-strategies).
13. [ALLPCB: lỗi chữ in trên bảng mạch](https://www.allpcb.com/allelectrohub/troubleshooting-common-pcb-legend-printing-defects-a-practical-guide).

Chưa có người bản ngữ trong ngành đọc lại các bảng này.
