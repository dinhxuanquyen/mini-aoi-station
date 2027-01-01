import { useState } from "react";

import Bi from "../../components/Bi.jsx";

/** Nhắc khi hàm quyết định còn trống, hoặc khi đã viết xong mà còn bảng cũ chưa được tính. */
export function RulesNotice({ state, onFill, busy }) {
  const problems = Object.values(state.rules).filter(Boolean);
  if (problems.length) {
    return (
      <div className="notice">
        <b><Bi k="none" /></b>
        <p>
          Máy vẫn tìm khung lỗi, nhưng chưa nói được bảng ĐẠT hay LỖI. Việc còn lại trong{" "}
          <code>src/aoi/inspection/decision.py</code>: {problems.join("; ")}.
        </p>
      </div>
    );
  }
  if (!state.undecided_boards) return null;
  return (
    <div className="notice">
      <p>Còn {state.undecided_boards} bảng chạy từ lúc chưa có quy tắc quyết định.</p>
      <button type="button" disabled={busy} onClick={onFill}>
        Tính quyết định cho các bảng này
      </button>
    </div>
  );
}

export function Thresholds({ value, onSave }) {
  const [draft, setDraft] = useState(value);
  const changed = draft.review_from !== value.review_from || draft.fail_from !== value.fail_from;
  const wrong = draft.review_from > draft.fail_from;
  const slider = (key, label) => (
    <label className="slider">
      <Bi k={label} />
      <output>{Math.round(draft[key] * 100)}%</output>
      <input
        type="range"
        min="0.05"
        max="1"
        step="0.01"
        value={draft[key]}
        onChange={(event) => setDraft({ ...draft, [key]: Number(event.target.value) })}
      />
    </label>
  );
  return (
    <section>
      <h2><Bi k="thresholds" /></h2>
      {slider("review_from", "reviewFrom")}
      {slider("fail_from", "failFrom")}
      {wrong && <p className="alarm">Mức “cần kiểm tra” phải thấp hơn hoặc bằng mức “lỗi”.</p>}
      <button type="button" disabled={!changed || wrong} onClick={() => onSave(draft)}>
        <Bi k="saveThresholds" />
      </button>
      <p className="hint">Bảng đã kiểm tra giữ ngưỡng cũ.</p>
    </section>
  );
}

export function Incidents({ list, onChange }) {
  const enabled = list.filter((item) => item.enabled).map((item) => item.id);
  const toggle = (id) => onChange(enabled.includes(id) ? enabled.filter((e) => e !== id) : [...enabled, id]);
  return (
    <section>
      <h2><Bi k="incidents" /></h2>
      {list.map((item) => (
        <label key={item.id} className="check">
          <input type="checkbox" checked={item.enabled} onChange={() => toggle(item.id)} />
          <Bi text={[item.name, item.name_zh]} />
        </label>
      ))}
    </section>
  );
}
