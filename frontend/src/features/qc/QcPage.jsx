import { useCallback, useEffect, useState } from "react";

import { request } from "../../api/client.js";
import Bi from "../../components/Bi.jsx";
import BoardMap from "../../components/BoardMap.jsx";
import { go, usePolling, useTask } from "../../components/hooks.js";
import Verdict from "../../components/Verdict.jsx";
import { shortTime, vi } from "../../i18n.js";
import ImageReview from "./ImageReview.jsx";

const FILTERS = ["waiting", "reviewed", "all"];
const needsReview = (image) => !image.done && (image.box_count > 0 || image.problem);

export default function QcPage({ defects, route }) {
  const [show, setShow] = useState("waiting");
  const [serial, setSerial] = useState("");
  const [boards, setBoards] = useState(null);
  const [board, setBoard] = useState(null);
  const [image, setImage] = useState(null);
  const { busy, error, run } = useTask();
  const boardId = Number(route[0]) || null;
  const imageId = Number(route[1]) || null;

  const loadList = useCallback(
    () =>
      request(`/boards?${new URLSearchParams({ show, serial, limit: 100 })}`)
        .then(setBoards)
        .catch(() => {}), // lỗi nối máy chủ đã hiện ở phần bên phải
    [show, serial],
  );
  usePolling(loadList, 5);
  useEffect(() => {
    loadList();
  }, [loadList]);

  useEffect(() => {
    if (!boardId) return undefined;
    let current = true;
    run(async () => {
      const next = await request(`/boards/${boardId}`);
      const wanted =
        next.images.find((i) => i.id === imageId) ?? next.images.find(needsReview) ?? next.images[0] ?? null;
      const detail = wanted && (await request(`/images/${wanted.id}`));
      if (current) {
        setBoard(next);
        setImage(detail);
      }
    });
    return () => {
      current = false;
    };
  }, [boardId, imageId, run]);

  /** Gửi một xác nhận, rồi lấy lại kết quả cả bảng. Trả về ảnh mới nếu thành công. */
  const send = (path, method, body) =>
    run(async () => {
      const detail = await request(path, method, body);
      const next = await request(`/boards/${board.id}`);
      setImage(detail);
      setBoard(next);
      loadList();
      if (body?.action === "image_done") {
        const following = next.images.find(needsReview);
        if (following) go("qc", board.id, following.id);
      }
      return detail;
    });

  return (
    <div className="qc">
      <aside className="qc-list">
        <div className="tabs" role="group" aria-label="Lọc bảng">
          {FILTERS.map((name) => (
            <button key={name} type="button" aria-pressed={show === name} onClick={() => setShow(name)}>
              <Bi k={name} />
            </button>
          ))}
        </div>
        <input
          type="search"
          placeholder={vi("search")}
          aria-label={vi("search")}
          value={serial}
          onChange={(event) => setSerial(event.target.value)}
        />
        <ul>
          {boards?.map((item) => (
            <li key={item.id}>
              <a href={`#/qc/${item.id}`} aria-current={item.id === boardId ? "true" : undefined}>
                <b>{item.serial}</b>
                <span>
                  {item.station}, {shortTime(item.captured_at)}
                </span>
                <Verdict value={item.final_verdict} />
                <span>
                  {item.images_waiting > 0 ? `${item.images_waiting} ảnh chờ xem` : "không còn ảnh chờ"}
                  {item.received_images < item.expected_images &&
                    `, thiếu ${item.expected_images - item.received_images} ảnh`}
                </span>
              </a>
            </li>
          ))}
        </ul>
        {boards?.length === 0 && (
          <p className="empty">
            {show === "waiting" && !serial ? "Không còn bảng nào chờ xem." : "Không có bảng nào khớp."}
          </p>
        )}
      </aside>

      <section className="qc-main">
        {error && <p className="alarm" role="alert">{error}</p>}
        {!board && !error && <p className="empty">Chọn một bảng ở bên trái để bắt đầu xem.</p>}
        {board && (
          <>
            <header className="board-head">
              <div>
                <h1>{board.serial}</h1>
                <p>
                  {board.station}, <Bi k={board.shift} />, {shortTime(board.captured_at)}
                </p>
              </div>
              <dl>
                <div>
                  <dt>Máy nói</dt>
                  <dd><Verdict value={board.machine_verdict} /></dd>
                </div>
                <div>
                  <dt>Sau khi QC xem</dt>
                  <dd><Verdict value={board.final_verdict} /></dd>
                </div>
              </dl>
            </header>
            {image ? (
              <ImageReview
                key={image.id}
                image={image}
                defects={defects}
                busy={busy}
                onReview={(body) => send(`/images/${image.id}/reviews`, "POST", body)}
                onRemove={(id) => send(`/reviews/${id}`, "DELETE")}
                map={<BoardMap board={board} selected={image.id} onSelect={(id) => go("qc", board.id, id)} />}
              />
            ) : (
              <p className="alarm">Bảng này không nhận được ảnh nào. Phải chụp lại.</p>
            )}
          </>
        )}
      </section>
    </div>
  );
}
