# Trợ lý hỏi đáp

Trợ lý chỉ trả lời từ [sổ tay giả lập](handbook/README.md) và luôn chỉ ra mục đã dùng. Không tìm thấy thì nói không biết.

## Một câu hỏi đi qua đâu

1. `assistant/search.py` tìm các mục khớp câu hỏi bằng BM25: mục chứa nhiều từ của câu hỏi được điểm cao, từ hiếm tính nặng hơn.
   Hiểu câu hỏi không dấu và tên lỗi bằng tiếng Trung, tiếng Anh.
2. Mục tốt nhất phủ dưới 50% câu hỏi thì dừng và nói không biết. Giới hạn này chọn bằng nhóm câu hỏi `tune`.
3. Chưa có khóa API: đưa nguyên văn mục sổ tay, không viết thêm chữ nào.
4. Có khóa API: LLM viết câu trả lời từ tối đa 4 mục. Mỗi ý phải kèm mã mục và một đoạn chép nguyên văn.
5. `assistant/answer.py` đối chiếu từng ý: mục có thật không, đoạn chép có đúng trong mục không, có con số lạ không.
   Một ý sai là bỏ cả câu trả lời và quay về bước 3.

Bước 5 là kiểm tra máy móc. Nó bắt được nguồn bịa và số bịa, không bắt được câu hiểu sai nghĩa. Vì vậy màn hình luôn hiện đoạn gốc bên cạnh.

## Bật câu trả lời từ LLM

1. Tạo khóa API ở trang quản lý của dịch vụ. Hiện code hỗ trợ một dịch vụ là Anthropic.
2. Chép `.env.example` thành `.env`, điền `LLM_API_KEY`. File `.env` không được đưa lên GitHub.
3. `pip install -e ".[dev]"`, rồi khởi động lại backend. Trang Trợ lý sẽ ghi "Có LLM viết câu trả lời".

Mỗi câu hỏi qua được bước 2 là một lần gọi có tính tiền. Khi gọi, câu hỏi và các mục sổ tay được gửi tới dịch vụ đó,
nên đừng hỏi kèm thông tin riêng. Dùng model khác thì đặt `LLM_MODEL`. Dùng dịch vụ khác thì viết thêm một lớp trong `assistant/llm.py`.

**Chưa chạy với LLM thật**, mới thử bằng LLM giả trong test, vì dự án chưa có khóa.

## Chấm

```powershell
python scripts/eval_assistant.py         # không cần khóa, không tốn tiền
python scripts/eval_assistant.py --llm   # gọi LLM thật, mỗi câu tối đa một lần gọi
```

Kết quả khi không có LLM, chi tiết ở [reports/step7/assistant_eval.md](../reports/step7/assistant_eval.md):

| Bộ câu hỏi | Tìm đúng mục | Câu bẫy: nói không biết |
|---|---|---|
| Dùng để chọn giới hạn | 13/13 | 8/9 |
| Để riêng để chấm | 15/17 | 8/11 |
| Của Quyền | chưa có | chưa có |

Người viết trợ lý cũng là người soạn hai bộ đầu, nên điểm thật có thể thấp hơn.

Kiểu sai hay gặp: tìm theo từ nên không hiểu nghĩa. "Dung dịch ăn mòn đổ bỏ ở đâu?" có đủ từ trong sổ tay nhưng sổ tay không nói chuyện đổ bỏ.
"Ai được phép chỉnh ngưỡng?" thì ngược lại, sổ tay viết là "đổi ngưỡng" nên máy không nhận ra. Đây là lý do cần LLM ở bước 4.

## Bài của Quyền

1. Đọc 11 quy trình trong `docs/handbook/`, sửa chỗ thấy vô lý và viết thêm ít nhất một quy trình của mình.
2. Viết bộ câu hỏi bẫy vào `configs/assistant_questions_mine.yaml`, rồi chạy chấm.
3. Chọn một câu máy trả lời sai và giải thích vì sao, trước khi sửa bất cứ gì.
