import { useState } from "react";

import { request } from "../../api/client.js";
import Bi from "../../components/Bi.jsx";
import { useTask } from "../../components/hooks.js";
import { mondayOf } from "./format.js";

/** Máy điền số, người viết phần nhận xét. */
export default function WeeklyReport({ latest }) {
  const [start, setStart] = useState(() => mondayOf(latest));
  const [text, setText] = useState(null);
  const { busy, error, run } = useTask();

  const create = () => run(async () => setText(await request(`/stats/weekly?start=${start}`)));
  const download = () => {
    const url = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
    const link = Object.assign(document.createElement("a"), { href: url, download: `bao-cao-tuan-${start}.md` });
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <section className="sheet wide">
      <h2><Bi k="weekly" /></h2>
      <div className="filters">
        <label>
          Bắt đầu từ ngày
          <input type="date" value={start} onChange={(event) => setStart(event.target.value)} />
        </label>
        <button type="button" disabled={busy || !start} onClick={create}>Lập báo cáo 7 ngày</button>
        {text && <button type="button" onClick={download}>Tải file .md</button>}
      </div>
      {error && <p className="alarm" role="alert">{error}</p>}
      {text && (
        <>
          <p className="hint">Sửa được ngay tại đây. Phần “Nhận xét” để bạn tự viết.</p>
          <textarea className="report" rows="24" value={text} onChange={(event) => setText(event.target.value)} />
        </>
      )}
    </section>
  );
}
