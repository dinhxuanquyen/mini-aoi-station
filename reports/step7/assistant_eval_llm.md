# Chấm trợ lý: có LLM, model qwen3.5:4b

| Bộ câu hỏi | Tìm đúng mục | Câu bẫy: nói không biết |
|---|---|---|
| Câu dùng để chọn giới hạn | 13/13 | 9/9 |
| Câu để riêng để chấm | 14/17 | 11/11 |
| Câu hỏi của Quyền | chưa có câu hỏi | chưa có câu hỏi |

## Câu trả lời sai

- cao dong thua bang gi Phải là SOP-05#2, máy đưa SOP-05#1, SOP-05#2. (Câu để riêng để chấm)
- Muốn xem lại lịch sử một bảng theo số seri thì vào đâu? Phải là SOP-09#2, máy đưa không biết. (Câu để riêng để chấm)
- Ai được phép chỉnh ngưỡng? Phải là SOP-10#1, máy đưa không biết. (Câu để riêng để chấm)

## LLM viết gì

Bảng trên chỉ chấm nguồn được dẫn. Câu chữ đúng hay sai phải đọc bằng mắt.
LLM viết được 28 câu, 0 câu bị bỏ và thay bằng nguyên văn sổ tay.
Mỗi câu chờ khoảng 17.5 giây (trung vị), lâu nhất 33.9 giây.

- **Bảng bị đứt mạch thì có sửa được không?** Có sửa được nếu đường mạch rộng từ 0,3 mm trở lên và chỗ đứt ngắn hơn 2 mm. [SOP-01#2] Không sửa được nếu đường mạch hẹp hơn hoặc chỗ đứt nằm dưới chân linh kiện, lúc đó phải hủy bảng. [SOP-01#2] Bảng đã nối phải đo thông mạch lại và có chữ ký của trưởng ca. [SOP-01#2]
- **Vì sao không được cấp điện cho bảng chập mạch?** Cấp điện có thể gây cháy đường mạch và hỏng máy đo. [SOP-02#1]
- **Cắt cầu đồng xong phải đo điện trở bao nhiêu?** Phải đo điện trở cách điện đạt từ 10 megaôm trở lên. [SOP-02#2]
- **Đường mạch bị chuột cắn còn 70% bề rộng thì làm gì?** Giữ bảng lại và xử lý như bảng lỗi. [SOP-03#1] Nối thêm dây đồng chạy song song. [SOP-03#2]
- **gai dong xu ly the nao** Đo khoảng cách từ đầu gai đến đường mạch gần nhất. [SOP-04#1] Nếu khoảng cách từ 0,15 mm trở lên thì chấp nhận và ghi chú. [SOP-04#1] Nếu gần hơn 0,15 mm thì phải gọt gai. [SOP-04#1] Dùng dao khắc dưới kính hiển vi để gọt gai. [SOP-04#2] Sau khi gọt xong cần thổi sạch vụn đồng rồi chụp lại ảnh. [SOP-04#2]
- **Nguyên nhân gây ra đồng thừa** Dị vật hoặc bọt khí che mặt đồng nên dung dịch ăn mòn không chạm tới. [SOP-05#3] Kiểm tra bộ lọc của bể ăn mòn. [SOP-05#3]
- **针孔 có bịt bằng thiếc được không** Không được bịt lỗ kim bằng thiếc. [SOP-06#2] Lỗ kim trên chân hàn thì hủy bảng. [SOP-06#2] Lỗ nhỏ hơn 0,1 mm nằm giữa vùng đồng lớn thì chấp nhận. [SOP-06#1] Lỗ nằm trên đường mạch, hoặc trên chân hàn, thì giữ bảng lại. [SOP-06#1]
- **Máy báo nhầm nhiều quá, tăng ngưỡng lên được không?** Không được tăng ngưỡng độ tin cậy chỉ để máy hết báo. [SOP-07#2] Việc tăng ngưỡng như vậy có thể khiến lỗi thật lọt qua. [SOP-07#2]
- **Ảnh ở trạm bị tối thì làm sao?** Dừng nhận bảng ở trạm đó. [SOP-08#1] Lau kính và đèn, chụp lại tấm chuẩn trắng. [SOP-08#1] Nếu vẫn tối thì thay đèn và ghi giờ thay vào sổ máy. [SOP-08#1] Đèn được thay định kỳ sau mỗi 2.000 giờ chạy. [SOP-08#1]
- **Ai được quyền thả lô hàng đang giữ?** Trưởng ca là người quyết định thả lô hàng. [SOP-09#1] QC phải xem xong toàn bộ lô hàng trước khi thả. [SOP-09#3] Người đã kiểm tra lô hàng không được tự ký thả lô đó. [SOP-09#3]
- **Ảnh kiểm tra phải lưu trong bao lâu?** Ảnh kiểm tra được lưu 24 tháng. [SOP-09#4] Ảnh của bảng bị khách trả lại được lưu 5 năm. [SOP-09#4]
- **Khi nào phải quay về model cũ?** Trong 4 giờ đầu sau khi đổi, nếu có một lỗi thật bị bỏ sót hoặc báo nhầm tăng gấp đôi thì quay về bản trước ngay. [SOP-10#3]
- **Đầu ca cần chạy bảng chuẩn nào?** Đầu ca cần chạy 1 bảng chuẩn tốt và 1 bảng chuẩn có lỗi. [SOP-11#2]
- **Mấy bảng đứt mạch trong một giờ thì phải gọi kỹ sư?** Phải gọi kỹ sư khi có 3 bảng đứt mạch trong một giờ ở cùng một trạm. [SOP-01#4]
- **Nối dây đồng cho chỗ đứt được tối đa mấy chỗ?** Mỗi bảng tối đa được phép nối 2 chỗ. [SOP-01#2]
- **短路 nguyên nhân do đâu** Nguyên nhân là do ăn mòn chưa đủ thời gian, dung dịch ăn mòn yếu, hoặc có dị vật che lớp đồng cần bỏ đi. [SOP-02#3] Nguyên nhân khác là do cầu đồng nối hai đường mạch ở lớp ngoài bị cắt không đúng cách. [SOP-02#2]
- **Gặp chập mạch liên tiếp có phải dừng trạm không?** Có, phải dừng trạm. [SOP-02#4]
- **mousebite chấp nhận được khi nào** Chấp nhận khi bề rộng đường mạch còn lại từ 80% bề rộng thiết kế trở lên. [SOP-03#1] Chấp nhận khi mẩu đồng thừa nằm riêng, cách mọi đường mạch từ 0,2 mm trở lên và nhỏ hơn 0,5 mm. [SOP-05#1]
- **Gai cách đường mạch bên cạnh 0,1 mm có phải gọt không?** Không cần gọt vì kích thước này nằm trong giới hạn chấp nhận. [SOP-04#1] Chỉ gọt khi kích thước gai lớn hơn 0,15 mm. [SOP-04#1]
- **cao dong thua bang gi** Đồng thừa được chấp nhận nếu nằm riêng, cách mọi đường mạch từ 0,2 mm trở lên và nhỏ hơn 0,5 mm. [SOP-05#1] Các trường hợp còn lại phải cạo bỏ. [SOP-05#1] Khi cạo bỏ, dùng dao khắc cạo nhẹ, dán băng dính lấy vụn đồng, lau bằng cồn IPA rồi chụp lại ảnh. [SOP-05#2] Nếu cạo lẹm vào lớp nền sâu hơn 0,1 mm thì hủy bảng. [SOP-05#2]
- **Lỗ kim trên chân hàn xử lý ra sao?** Lỗ kim trên chân hàn thì hủy bảng. [SOP-06#2] Không được bịt lỗ kim trên chân hàn bằng thiếc. [SOP-06#2]
- **Ống kính bị bụi làm ảnh mờ, phải làm gì?** Kiểm tra ống kính có bám bụi không. [SOP-08#2] Nếu vẫn mờ thì chỉnh lại tiêu cự bằng tấm chuẩn. [SOP-08#2] Chụp thử 3 bảng tốt trước khi chạy tiếp. [SOP-08#2]
- **Ảnh lệch bao nhiêu pixel thì phải căn lại máy?** Ảnh lệch quá 5 pixel so với mẫu thì phải căn lại máy trước khi chạy tiếp. [SOP-08#3]
- **Bao lâu thì thay đèn một lần?** Đèn được thay định kỳ sau mỗi 2.000 giờ chạy. [SOP-08#1]
- **Những bảng đã chạy khi ảnh bị hỏng có phải quét lại không?** Có, cần quét lại tất cả các bảng từ bảng xấu đầu tiên đến bảng xấu cuối cùng. [SOP-08#5] Nếu vẫn thiếu ảnh hoặc file hỏng sau khi quét, cần chuyển bảng cho QC xem tay và báo kỹ sư máy. [SOP-08#4]
- **Có được đổi model giữa ca không?** Không được đổi model giữa ca. [SOP-10#2] Model mới phải được đổi vào lúc giao ca. [SOP-10#2]
- **Giao ca cần ghi những gì vào sổ?** Ghi số bảng đã chạy, số bảng đang giữ, cảnh báo còn mở, ngưỡng và model đang dùng. [SOP-11#1] Hai trưởng ca cùng ký sổ. [SOP-11#1] Ghi lý do, ngưỡng cũ và ngưỡng mới vào sổ ca khi đổi ngưỡng. [SOP-10#1]
- **Ca đêm bắt đầu lúc mấy giờ?** Ca đêm bắt đầu lúc 18 giờ. [SOP-11#3]
