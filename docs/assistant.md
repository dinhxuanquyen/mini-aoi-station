# Trợ lý hỏi đáp

Trợ lý chỉ trả lời từ [sổ tay giả lập](handbook/README.md) và luôn chỉ ra mục đã dùng. Không tìm thấy thì nói không biết.

## Một câu hỏi đi qua đâu

1. `assistant/search.py` tìm các mục khớp câu hỏi bằng BM25: mục chứa nhiều từ của câu hỏi được điểm cao, từ hiếm tính nặng hơn.
   Hiểu câu hỏi không dấu và tên lỗi bằng tiếng Trung, tiếng Anh.
2. Mục tốt nhất phủ dưới 50% câu hỏi thì dừng và nói không biết. Giới hạn này chọn bằng nhóm câu hỏi `tune`.
3. Chưa bật LLM: đưa nguyên văn mục sổ tay, không viết thêm chữ nào.
4. Có LLM: LLM viết câu trả lời từ tối đa 4 mục. Mỗi ý phải kèm mã mục và một đoạn chép nguyên văn.
5. `assistant/answer.py` đối chiếu từng ý: mục có thật không, đoạn chép có đúng trong mục không, có con số lạ không.
   Một ý sai là bỏ cả câu trả lời và quay về bước 3.

Bước 5 là kiểm tra máy móc. Nó bắt được nguồn bịa và số bịa, không bắt được câu hiểu sai nghĩa. Vì vậy màn hình luôn hiện đoạn gốc bên cạnh.

## Bật câu trả lời từ LLM

Có hai cách, chọn bằng `LLM_PROVIDER` trong file `.env` (chép từ `.env.example`, không được đưa lên GitHub).

| | LLM nội bộ (`ollama`) | Dịch vụ bên ngoài (`anthropic`) |
|---|---|---|
| Model chạy ở đâu | Máy của mình hoặc máy chủ trong nhà máy | Máy chủ của nhà cung cấp |
| Sổ tay và câu hỏi | Không ra khỏi mạng nội bộ | Được gửi ra ngoài |
| Chi phí | Không tính tiền theo câu hỏi, cần card đồ họa | Tính tiền theo từng lần gọi |
| Đã thử với model thật | Rồi, số đo ở dưới | Chưa, vì chưa có khóa |

Cả hai đi qua cùng bước kiểm tra nguồn, đoạn trích và con số. Đây là dùng model mở có sẵn, không phải tự train một LLM.

### LLM nội bộ bằng Ollama (Windows)

Model mặc định là [Qwen3.5 4B](https://ollama.com/library/qwen3.5:4b): file tải 4,0 GB, giấy phép Apache 2.0, nhà phát hành ghi hỗ trợ
201 ngôn ngữ. Chọn bản này vì vừa card 6 GB. Khi chạy thử, Ollama báo model chiếm 4,0 GB, chưa tính phần đọc ảnh mà trợ lý không dùng.

1. Cài [Ollama cho Windows](https://ollama.com/download), từ bản 0.31.2. Bản cũ hơn có lỗi
   [bỏ qua khuôn JSON](https://github.com/ollama/ollama/issues/14645) với model này. Driver NVIDIA cần từ bản 551.61.
2. Tải model:

   ```powershell
   ollama pull qwen3.5:4b
   ```

3. Trong `.env`, đặt `LLM_PROVIDER=ollama`, các dòng LLM khác để trống.
4. Khởi động lại backend. Trang Trợ lý sẽ ghi "LLM nội bộ qwen3.5:4b viết câu trả lời".
5. Hỏi thử một câu rồi chạy `ollama ps`. Cột PROCESSOR ghi `100% GPU` là model nằm trọn trong card. Có phần CPU thì câu trả lời chậm hơn.

Muốn chắc chắn không có gì ra ngoài, đặt biến môi trường `OLLAMA_NO_CLOUD=1` rồi mở lại Ollama. Trợ lý cũng từ chối các model có đuôi `cloud`,
vì chúng chạy trên máy chủ của Ollama.

- Ollama đặt ở máy chủ khác trong nhà máy: điền địa chỉ vào `LLM_BASE_URL`. Ollama không có mật khẩu, nên chỉ mở cho mạng nội bộ.
- Backend chạy bằng Docker: để trống `LLM_DOCKER_URL` thì container gọi Ollama cài trên chính máy này. Cách này chưa thử trên Windows.
- Model khác: đặt `LLM_MODEL`, rồi chấm lại trước khi dùng.

### Dịch vụ bên ngoài

1. Tạo khóa API ở trang quản lý của dịch vụ. Hiện code hỗ trợ Anthropic.
2. Trong `.env`, đặt `LLM_PROVIDER=anthropic` và điền `LLM_API_KEY`.
3. `pip install -e ".[dev]"`, rồi khởi động lại backend.

Mỗi câu hỏi qua được bước 2 ở trên là một lần gọi có tính tiền. Đừng hỏi kèm thông tin riêng.

## Chấm

```powershell
python scripts/eval_assistant.py         # không cần khóa, không tốn tiền
python scripts/eval_assistant.py --llm   # gọi LLM đặt trong .env, dịch vụ bên ngoài thì tốn tiền
```

| Bộ câu hỏi | Cách chạy | Dẫn đúng mục | Câu bẫy: nói không biết |
|---|---|---|---|
| Dùng để chọn giới hạn | không có LLM | 11/13 | 8/9 |
| Để riêng để chấm | không có LLM | 13/17 | 10/11 |
| Cả hai bộ | có LLM | chưa đo | chưa đo |
| Do người khác soạn | | chưa có | chưa có |

Chi tiết: [assistant_eval.md](../reports/assistant/assistant_eval.md).

Sổ tay và câu hỏi đã viết lại cho lỗi linh kiện và mối hàn, nên phần có LLM phải đo lại. Lần đo trước, trên sổ tay cũ về bảng mạch trần,
Qwen3.5 4B chạy nội bộ dẫn đúng 14/17 mục và nói không biết ở 11/11 câu bẫy. Trong 28 câu nó viết có 2 câu sai nghĩa, một câu nói ngược sổ tay.
Bước kiểm tra máy móc không chặn được hai câu đó, vì vậy đừng làm theo câu trả lời mà không đọc đoạn gốc hiện ngay bên dưới.

Người viết trợ lý cũng là người soạn hai bộ đầu, nên điểm thật có thể thấp hơn.

Kiểu sai hay gặp khi không có LLM: tìm theo từ nên không hiểu nghĩa. "Nhiệt độ lò hàn đặt bao nhiêu độ?" có đủ từ trong sổ tay nhưng sổ tay không ghi con số nào.
"Ai được phép chỉnh ngưỡng?" thì ngược lại, sổ tay viết là "đổi ngưỡng" nên máy không nhận ra.
