import { useEffect, useRef, useState } from "react";

import { pictureUrl, referenceUrl } from "../../api/client.js";
import Bi from "../../components/Bi.jsx";
import { boxLabel, defectLabel, toMarks } from "../../components/boxLabels.js";
import BoxView from "../../components/BoxView.jsx";
import { vi } from "../../i18n.js";

const firstOpen = (image) => image.boxes.find((box) => !box.review)?.id ?? null;

/** Xem một ảnh nhỏ: xác nhận từng khung, vẽ khung bị bỏ sót, rồi bấm xem xong. */
export default function ImageReview({ image, defects, busy, onReview, onRemove, map }) {
  const [selected, setSelected] = useState(() => firstOpen(image) ?? image.boxes[0]?.id ?? null);
  const [classId, setClassId] = useState(0);
  const [note, setNote] = useState("");
  const [drawing, setDrawing] = useState(null); // null, "missed" hoặc "fix"
  const [zoom, setZoom] = useState(0);
  const left = useRef(null);
  const right = useRef(null);

  const box = image.boxes.find((b) => b.id === selected);
  const remaining = image.boxes.filter((b) => !b.review).length;
  const unreadable = image.problem === "bad_image";

  // Chọn khung khác thì điền sẵn những gì đã lưu của khung đó.
  useEffect(() => {
    setClassId(box?.review?.class_id || box?.class_id || 0);
    setNote(box?.review?.note ?? "");
  }, [selected]);

  const judge = async (action, extra = {}) => {
    if (!box || busy) return;
    const saved = await onReview({ action, detection_id: box.id, class_id: action === "confirmed" ? classId : 0, note, ...extra });
    if (saved && !extra.box) setSelected(firstOpen(saved) ?? box.id);
  };

  const draw = async (shape) => {
    setDrawing(null);
    if (drawing === "fix") await judge("confirmed", { box: shape });
    else await onReview({ action: "missed", box: shape, class_id: classId, note });
  };

  const pickClass = (id) => {
    setClassId(id);
    // Khung đã bấm Đúng lỗi thì đổi loại là lưu luôn, giữ nguyên khung đã vẽ lại nếu có.
    if (box?.review?.action === "confirmed") {
      const { x1, y1, x2, y2 } = box.review;
      onReview({ action: "confirmed", detection_id: box.id, class_id: id, note, box: { x1, y1, x2, y2 } });
    }
  };

  const onKey = (event) => {
    if (event.target.closest("input, textarea") || event.ctrlKey || event.metaKey || event.altKey) return;
    const key = event.key.toLowerCase();
    if (key === "d") judge("confirmed");
    else if (key === "b") judge("false_alarm");
    else if (key >= "1" && key <= "6") pickClass(Number(key));
    else if (key === "escape") setDrawing(null);
    else return;
    event.preventDefault();
  };
  const latestKey = useRef(onKey);
  latestKey.current = onKey;
  useEffect(() => {
    const listener = (event) => latestKey.current(event);
    window.addEventListener("keydown", listener);
    return () => window.removeEventListener("keydown", listener);
  }, []);

  const follow = (from, to) => () => {
    if (!from.current || !to.current) return;
    to.current.scrollLeft = from.current.scrollLeft;
    to.current.scrollTop = from.current.scrollTop;
  };

  return (
    <div className="review">
      <div className="review-pictures">
        <div className="row">
          <span className="strong">
            Hàng {image.row + 1}, cột {image.col + 1}
          </span>
          {[0, 1, 2, 3].map((value) => (
            <button key={value} type="button" aria-pressed={zoom === value} onClick={() => setZoom(value)}>
              {value ? `${value * 100}%` : "Vừa khung"}
            </button>
          ))}
          {drawing && <span className="drawing-hint">Kéo chuột trên ảnh chụp để vẽ khung</span>}
        </div>
        {image.problem && <p className="caution"><Bi k={image.problem} /></p>}
        <div className="pair">
          <figure>
            <figcaption><Bi k="picture" /></figcaption>
            <BoxView
              src={pictureUrl(image.id)}
              alt={`Ảnh chụp, ${image.boxes.length} khung máy báo`}
              boxes={toMarks(image, defects)}
              selected={selected}
              onSelect={(id) => !String(id).startsWith("m") && setSelected(id)}
              onDraw={drawing ? draw : undefined}
              zoom={zoom}
              scrollRef={left}
              onScroll={follow(left, right)}
            />
          </figure>
          <figure>
            <figcaption><Bi k="reference" /></figcaption>
            {image.board_type && !image.problem ? (
              <BoxView
                src={referenceUrl(image.id)}
                alt="Bảng tốt cùng loại"
                zoom={zoom}
                scrollRef={right}
                onScroll={follow(right, left)}
              />
            ) : (
              <p className="empty"><Bi k="noReference" /></p>
            )}
          </figure>
        </div>
        <div className="review-map">{map}</div>
      </div>

      <div className="review-side">
        {unreadable ? (
          <p className="hint">Ảnh không mở được thì không xác nhận được. Phải chụp lại bảng này.</p>
        ) : (
          <>
            {image.boxes.length > 0 && (
              <ol className="box-list is-long">
                {image.boxes.map((item, index) => (
                  <li key={item.id}>
                    <button type="button" aria-pressed={item.id === selected} onClick={() => setSelected(item.id)}>
                      <span>
                        Khung {index + 1}: {boxLabel(item, defects)}
                      </span>
                      <span className={`tag is-${item.review?.action ?? "open"}`}>
                        {item.review ? vi(item.review.action) : "chưa xem"}
                      </span>
                    </button>
                    {item.review && (
                      <button type="button" className="link" disabled={busy} onClick={() => onRemove(item.review.id)}>
                        {vi("remove")}
                      </button>
                    )}
                  </li>
                ))}
              </ol>
            )}
            {image.boxes.length === 0 && <p><Bi k="noBoxes" /></p>}

            <fieldset className="classes">
              <legend>
                <Bi k="defectType" /> <small>phím 1 đến 6</small>
              </legend>
              {defects.map((item) => (
                <button key={item.id} type="button" aria-pressed={classId === item.id} onClick={() => pickClass(item.id)}>
                  {item.id}. {item.vi} <span lang="zh-Hans">{item.zh}</span>
                </button>
              ))}
            </fieldset>
            <label className="note">
              <Bi k="note" />
              <textarea rows="2" maxLength="500" value={note} onChange={(event) => setNote(event.target.value)} />
            </label>

            {box && (
              <div className="judge">
                <button type="button" className="confirm" disabled={busy} onClick={() => judge("confirmed")}>
                  <Bi k="confirmed" /> <kbd>D</kbd>
                </button>
                <button type="button" disabled={busy} onClick={() => judge("false_alarm")}>
                  <Bi k="false_alarm" /> <kbd>B</kbd>
                </button>
              </div>
            )}
            {box && !classId && <p className="hint">Chưa chọn loại lỗi thì khung này chưa dùng để train lại được.</p>}

            <div className="row">
              {drawing ? (
                <button type="button" onClick={() => setDrawing(null)}><Bi k="cancel" /></button>
              ) : (
                <>
                  <button type="button" disabled={!classId} title={classId ? "" : "Chọn loại lỗi trước"} onClick={() => setDrawing("missed")}>
                    <Bi k="drawMissed" />
                  </button>
                  {box && (
                    <button type="button" onClick={() => setDrawing("fix")}><Bi k="fixBox" /></button>
                  )}
                </>
              )}
            </div>
            {image.missed.length > 0 && (
              <ul className="box-list">
                {image.missed.map((item) => (
                  <li key={item.id}>
                    <span>
                      {vi("missed")}: {defectLabel(item.class_id, defects)}
                      {item.note && ` (${item.note})`}
                    </span>
                    <button type="button" className="link" disabled={busy} onClick={() => onRemove(item.id)}>
                      Xóa khung
                    </button>
                  </li>
                ))}
              </ul>
            )}

            {image.done ? (
              <p className="done">✓ <Bi k="isDone" /></p>
            ) : (
              <button
                type="button"
                className="primary"
                disabled={busy || remaining > 0}
                onClick={() => onReview({ action: "image_done" })}
              >
                <Bi k="imageDone" />
              </button>
            )}
            {remaining > 0 && <p className="hint">Còn {remaining} khung chưa xác nhận.</p>}
          </>
        )}
      </div>
    </div>
  );
}
