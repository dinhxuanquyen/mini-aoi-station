import { useEffect, useState } from "react";

import { pictureUrl, request } from "../../api/client.js";
import Bi from "../../components/Bi.jsx";
import BoardMap from "../../components/BoardMap.jsx";
import { toMarks } from "../../components/boxLabels.js";
import BoxView from "../../components/BoxView.jsx";
import { go, usePolling, useTask } from "../../components/hooks.js";
import Verdict from "../../components/Verdict.jsx";
import { shortTime } from "../../i18n.js";
import { Incidents, RulesNotice, Thresholds } from "./StationControls.jsx";

/** Ảnh đáng xem nhất của bảng: ảnh có khung, rồi ảnh không soi được, rồi ảnh đầu tiên. */
const mostInteresting = (board) =>
  board.images.find((i) => i.box_count) ?? board.images.find((i) => i.problem) ?? board.images[0];

export default function StationPage({ defects }) {
  const [state, setState] = useState(null);
  const [pinned, setPinned] = useState(null); // id bảng đang giữ lại xem, null là theo bảng mới nhất
  const [board, setBoard] = useState(null);
  const [image, setImage] = useState(null);
  const [zoom, setZoom] = useState(0);
  const { busy, error, run } = useTask();

  const refresh = () => run(async () => setState(await request("/station")));
  usePolling(refresh, 1);

  const shownId = pinned ?? state?.recent[0]?.id ?? null;
  useEffect(() => {
    if (shownId === null) return undefined;
    let current = true;
    run(async () => {
      const next = await request(`/boards/${shownId}`);
      const first = mostInteresting(next);
      const detail = first ? await request(`/images/${first.id}`) : null;
      if (current) {
        setBoard(next);
        setImage(detail);
      }
    });
    return () => {
      current = false;
    };
  }, [shownId, state?.undecided_boards === 0, run]);

  if (!state) return <p className="empty">{error ?? "Đang nối với trạm"}</p>;

  const act = (path, method, body) =>
    run(async () => {
      await request(path, method, body);
      setState(await request("/station"));
    });
  const pickTile = (id) =>
    run(async () => {
      setPinned(board.id);
      setImage(await request(`/images/${id}`));
    });

  return (
    <div className="station">
      <section className="station-main">
        {(error || state.error) && <p className="alarm" role="alert">{state.error ?? error}</p>}
        {state.ticket && <p className="notice">Đang mở dữ liệu của {state.ticket}</p>}
        <RulesNotice state={state} onFill={() => act("/decisions/fill", "POST")} busy={busy} />

        {!board && (
          <p className="empty">Chưa có bảng nào qua trạm. Bấm “Chạy băng chuyền” hoặc “Đưa một bảng vào” ở bên phải.</p>
        )}
        {board && (
          <>
            <header className="board-head">
              <div>
                <h1>{board.serial}</h1>
                <p>
                  {board.station}, <Bi k={board.shift} />, {shortTime(board.captured_at)}
                </p>
              </div>
              <Verdict value={board.final_verdict} size="is-large" />
            </header>
            <div className="board-body">
              <section>
                <h2>
                  <Bi k="boardMap" />
                  <span>
                    {board.received_images}/{board.expected_images} ảnh, {board.box_count} khung
                  </span>
                </h2>
                <BoardMap board={board} selected={image?.id} onSelect={pickTile} />
                <div className="row">
                  <button type="button" aria-pressed={pinned === null} onClick={() => setPinned(null)}>
                    <Bi k="latest" />
                  </button>
                  <button type="button" onClick={() => go("qc", board.id, image?.id ?? "")}>
                    <Bi k="openQc" />
                  </button>
                </div>
              </section>
              {image && (
                <section>
                  <h2>
                    <span className="strong">
                      Hàng {image.row + 1}, cột {image.col + 1}
                    </span>
                    <span>
                      {image.duration_ms === null ? "chưa soi" : `soi trong ${image.duration_ms.toFixed(1)} ms`}
                    </span>
                  </h2>
                  <BoxView
                    key={image.id}
                    src={pictureUrl(image.id)}
                    alt={`Ảnh hàng ${image.row + 1}, cột ${image.col + 1}, ${image.boxes.length} khung lỗi`}
                    boxes={toMarks(image, defects)}
                    selected={image.boxes[0]?.id}
                    zoom={zoom}
                  />
                  <div className="row">
                    {[0, 1, 2, 3].map((value) => (
                      <button key={value} type="button" aria-pressed={zoom === value} onClick={() => setZoom(value)}>
                        {value ? `${value * 100}%` : "Vừa khung"}
                      </button>
                    ))}
                  </div>
                  {image.problem && <p className="caution"><Bi k={image.problem} /></p>}
                  {!image.problem && image.boxes.length === 0 && <p><Bi k="noBoxes" /></p>}
                </section>
              )}
            </div>
          </>
        )}

        <section className="belt">
          <h2><Bi k="recent" /></h2>
          <ol>
            {state.recent.map((item) => (
              <li key={item.id}>
                <button type="button" aria-pressed={item.id === shownId} onClick={() => setPinned(item.id)}>
                  <b>{item.serial.slice(-6)}</b>
                  <span>{item.station}</span>
                  <Verdict value={item.final_verdict} />
                  <span>
                    {item.box_count} khung
                    {item.received_images < item.expected_images &&
                      `, thiếu ${item.expected_images - item.received_images} ảnh`}
                  </span>
                </button>
              </li>
            ))}
          </ol>
        </section>
      </section>

      <aside className="station-side">
        <section>
          <p className={`belt-state ${state.running ? "is-running" : ""}`}>
            <Bi k={state.running ? "running" : "paused"} />
          </p>
          <button
            type="button"
            className="primary"
            onClick={() => act(state.running ? "/station/pause" : "/station/start", "POST")}
          >
            <Bi k={state.running ? "pause" : "start"} />
          </button>
          <button type="button" disabled={state.running} onClick={() => act("/station/step", "POST")}>
            <Bi k="step" />
          </button>
        </section>
        <section>
          <h2><Bi k="model" /></h2>
          <p className="strong">{state.model.name}</p>
          {state.model.method === "b1" && (
            <p className="hint">Cách này không biết loại lỗi. Độ tin cậy của nó là mức màu vượt khỏi khoảng của bảng tốt, không phải xác suất.</p>
          )}
        </section>
        <Thresholds
          key={`${state.thresholds.review_from}-${state.thresholds.fail_from}`}
          value={state.thresholds}
          onSave={(next) => act("/station/thresholds", "PUT", next)}
        />
        {!state.ticket && (
          <Incidents
            list={state.incidents}
            onChange={(enabled) => act("/station/incidents", "PUT", { enabled })}
          />
        )}
      </aside>
    </div>
  );
}
