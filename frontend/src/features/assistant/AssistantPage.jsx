import { useEffect, useRef, useState } from "react";

import { request } from "../../api/client.js";
import Bi from "../../components/Bi.jsx";
import { useTask } from "../../components/hooks.js";
import "../stats/stats.css";
import "./assistant.css";
import { groupByProcedure, markQuotes } from "./quote.js";

const EXAMPLES = [
  "Bảng thiếu linh kiện có sửa được không?",
  "Máy báo nhầm nhiều, tăng ngưỡng được không?",
  "连锡 thì làm gì ngay?",
  "Nhiệt độ lò hàn đặt bao nhiêu độ?",
];

export default function AssistantPage() {
  const [info, setInfo] = useState(null);
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState([]); // mới nhất ở đầu
  const count = useRef(0);
  const { busy, error, run } = useTask();

  useEffect(() => {
    run(async () => setInfo(await request("/assistant")));
  }, []);

  const ask = (text) =>
    run(async () => {
      const answer = await request("/assistant/ask", "POST", { question: text });
      count.current += 1;
      setTurns((old) => [{ id: count.current, question: text, ...answer }, ...old]);
      setQuestion("");
    });

  if (!info) return <p className="empty">{error ?? "Đang đọc sổ tay"}</p>;

  return (
    <div className="stats assistant">
      <div className="assistant-main">
        <section className="sheet">
          <h2><Bi k="askHandbook" /></h2>
          <form
            className="ask"
            onSubmit={(event) => {
              event.preventDefault();
              ask(question);
            }}
          >
            <input
              type="text"
              aria-label="Câu hỏi"
              value={question}
              minLength="2"
              maxLength="500"
              required
              placeholder="Ví dụ: ảnh bị mờ thì làm gì?"
              onChange={(event) => setQuestion(event.target.value)}
            />
            <button type="submit" className="primary" disabled={busy}>{busy ? "Đang tìm" : <Bi k="ask" />}</button>
          </form>
          <p className="hint">
            {info.llm
              ? info.llm_server
                ? `LLM nội bộ ${info.llm_model} viết câu trả lời. Câu hỏi và sổ tay chỉ gửi tới máy ${info.llm_server}.`
                : "Có LLM viết câu trả lời. Câu hỏi được gửi tới dịch vụ bên ngoài, đừng ghi thông tin riêng."
              : info.llm_problem
                ? `LLM chưa bật được: ${info.llm_problem}. Trợ lý đưa nguyên văn sổ tay.`
                : "Chưa chọn LLM trong file .env. Trợ lý đưa nguyên văn mục sổ tay khớp nhất."}{" "}
            Sổ tay là tài liệu giả lập, không phải quy trình thật.
          </p>
          {error && <p className="alarm" role="alert">{error}</p>}
          {turns.length === 0 && (
            <div className="row">
              {EXAMPLES.map((text) => (
                <button key={text} type="button" disabled={busy} onClick={() => ask(text)}>{text}</button>
              ))}
            </div>
          )}
        </section>
        <div className="turns" aria-live="polite">
          {turns.map((turn) => <Turn key={turn.id} turn={turn} />)}
        </div>
      </div>
      <Contents passages={info.passages} />
    </div>
  );
}

function Turn({ turn }) {
  const number = (id) => turn.sources.findIndex((s) => s.id === id) + 1;
  return (
    <article className="sheet">
      <h2><span className="strong">{turn.question}</span></h2>
      {turn.status === "unknown" && <p className="unknown"><Bi k="unknownAnswer" /></p>}
      {turn.status === "extract" && (
        <p>Mục sổ tay gần câu hỏi nhất. Máy chỉ so từ, nên hãy đọc xem có đúng điều cần hỏi không.</p>
      )}
      {turn.status === "answered" && (
        <>
          <ul className="answer">
            {turn.statements.map((s, index) => <li key={index}>{s.text} <sup>[{number(s.source)}]</sup></li>)}
          </ul>
          <p className="hint">LLM có thể hiểu sai sổ tay. Đọc đoạn được tô bên dưới trước khi làm theo.</p>
        </>
      )}
      {turn.note && <p className="caution">{turn.note}.</p>}
      {turn.sources.length > 0 && (
        <>
          <h3><Bi k="sources" /></h3>
          <ol className="sources">
            {turn.sources.map((source) => (
              <li key={source.id}>
                <b>{source.label}</b>
                <blockquote>
                  {markQuotes(source.text, turn.statements.filter((s) => s.source === source.id).map((s) => s.quote)).map(
                    (part, index) => (part.cited ? <mark key={index}>{part.text}</mark> : part.text),
                  )}
                </blockquote>
                <small>docs/handbook/{source.file}</small>
              </li>
            ))}
          </ol>
        </>
      )}
    </article>
  );
}

function Contents({ passages }) {
  return (
    <aside className="sheet handbook">
      <h2><Bi k="handbook" /></h2>
      <ul>
        {groupByProcedure(passages).map((group) => (
          <li key={group.code}>
            <b>{group.code}</b> {group.title}
            <small>{group.sections.map((s) => s.heading).join(" · ")}</small>
          </li>
        ))}
      </ul>
    </aside>
  );
}
