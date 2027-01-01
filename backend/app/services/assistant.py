"""Giữ sổ tay đã đọc sẵn và kết nối LLM nếu có khóa."""

from aoi.assistant.answer import Answer, LlmError, answer
from aoi.assistant.handbook import load_handbook
from aoi.assistant.llm import create_llm
from aoi.assistant.search import HandbookSearch
from app.core.config import Settings
from app.services.conveyor import NotReadyError


class Assistant:
    def __init__(self, settings: Settings):
        self.config = settings.assistant
        self.search: HandbookSearch | None = None
        self.llm = None
        self.llm_problem: str | None = None  # có khóa nhưng vẫn không bật được
        self.handbook_problem: str | None = None
        try:
            passages = load_handbook(settings.handbook_dir)
            if not passages:
                raise ValueError(f"Không có file SOP-*.md nào trong {settings.handbook_dir.name}")
            self.search = HandbookSearch(passages)
        except (OSError, ValueError) as error:
            # Sổ tay viết sai chỉ làm hỏng trợ lý, trạm kiểm tra vẫn phải chạy.
            self.handbook_problem = str(error)
        if settings.llm:
            try:
                self.llm = create_llm(settings.llm.provider, settings.llm.api_key, settings.llm.model)
            except LlmError as error:
                self.llm_problem = str(error)

    def passages(self) -> list:
        return list(self._ready().passages.values())

    def ask(self, question: str) -> Answer:
        return answer(question, self._ready(), self.llm, self.config)

    def _ready(self) -> HandbookSearch:
        if self.search is None:
            raise NotReadyError(f"Sổ tay chưa đọc được. {self.handbook_problem}")
        return self.search
