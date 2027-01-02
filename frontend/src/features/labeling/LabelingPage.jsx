import { useCallback, useEffect, useRef, useState } from "react";

import { exampleUrl, fetchClasses, fetchImages, fetchLabels, imageUrl, saveLabels } from "./api.js";
import BoxCanvas from "./BoxCanvas.jsx";
import "./labeling.css";

const STATUS = { new: "Chưa gán", draft: "Đang làm", approved: "Đã duyệt" };
const ZOOMS = [0.5, 1, 2, 3];

export default function LabelingPage() {
  const [classes, setClasses] = useState([]);
  const [images, setImages] = useState([]);
  const [doc, setDoc] = useState(null); // ảnh đang mở: name, width, height, status
  const [boxes, setBoxes] = useState([]);
  const [history, setHistory] = useState([]); // các bản trước đó, cho nút Hoàn tác
  const [selected, setSelected] = useState(null);
  const [classId, setClassId] = useState(1);
  const [zoom, setZoom] = useState(0.5);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);
  const left = useRef(null);
  const right = useRef(null);

  const report = (text, isError = false) => setMessage({ text, isError });

  const show = useCallback((labels) => {
    setDoc(labels);
    setBoxes(labels.boxes);
    setHistory([]);
    setSelected(null);
    setDirty(false);
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const [classList, imageList] = await Promise.all([fetchClasses(), fetchImages()]);
        setClasses(classList);
        setImages(imageList);
        const first = imageList.find((image) => image.status !== "approved") ?? imageList[0];
        if (first) show(await fetchLabels(first.name));
      } catch (error) {
        report(error.message, true);
      }
    })();
  }, [show]);

  useEffect(() => {
    if (!dirty) return undefined;
    const warn = (event) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const edit = (next) => {
    setHistory([...history, boxes]);
    setBoxes(next);
    setDirty(true);
    setMessage(null);
  };

  const undo = () => {
    if (!history.length) return;
    setBoxes(history.at(-1));
    setHistory(history.slice(0, -1));
    setSelected(null);
    setDirty(true);
  };

  const remove = () => {
    if (selected === null) return;
    edit(boxes.filter((_, index) => index !== selected));
    setSelected(null);
  };

  const pickClass = (id) => {
    setClassId(id);
    if (selected !== null && boxes[selected].class_id !== id) {
      edit(boxes.map((box, index) => (index === selected ? { ...box, class_id: id } : box)));
    }
  };

  const select = (index) => {
    setSelected(index);
    if (index !== null) setClassId(boxes[index].class_id);
  };

  const store = async (approved) => {
    const saved = await saveLabels(doc.name, boxes, approved);
    setImages((list) =>
      list.map((image) =>
        image.name === saved.name ? { name: saved.name, status: saved.status, box_count: saved.boxes.length } : image,
      ),
    );
    return saved;
  };

  /** Chạy một việc có gọi máy chủ. Hỏng thì báo lỗi và giữ nguyên khung đang vẽ. */
  const run = async (work) => {
    setBusy(true);
    try {
      await work();
    } catch (error) {
      report(error.message, true);
    } finally {
      setBusy(false);
    }
  };

  const save = (approved) =>
    run(async () => {
      show(await store(approved));
      report(approved ? "Đã duyệt ảnh này" : "Đã lưu nháp");
    });

  const open = (name) =>
    run(async () => {
      if (name === doc?.name) return;
      if (dirty) await store(false); // chuyển ảnh thì tự lưu, không để mất công vẽ
      show(await fetchLabels(name));
      setMessage(null);
    });

  const onKey = (event) => {
    if (event.target.closest("input, textarea, select") || busy || !doc) return;
    if (event.key >= "1" && event.key <= "6" && !event.ctrlKey && !event.altKey) pickClass(Number(event.key));
    else if (event.key === "Delete" || event.key === "Backspace") remove();
    else if (event.key === "Escape") setSelected(null);
    else if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") undo();
    else if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") save(false);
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

  /** Cuộn một bên thì bên kia cuộn theo, để luôn so đúng chỗ. */
  const syncScroll = (from, to) => {
    if (!from.current || !to.current) return;
    to.current.scrollLeft = from.current.scrollLeft;
    to.current.scrollTop = from.current.scrollTop;
  };

  const current = classes.find((item) => item.id === classId);
  const approvedCount = images.filter((image) => image.status === "approved").length;

  return (
    <div className="lb-page">
      <aside className="lb-images" aria-label="Danh sách ảnh">
        <h2>
          Ảnh cần gán{" "}
          <span>
            {approvedCount}/{images.length} đã duyệt
          </span>
        </h2>
        <ul>
          {images.map((image) => (
            <li key={image.name}>
              <button
                type="button"
                disabled={busy}
                aria-current={image.name === doc?.name}
                onClick={() => open(image.name)}
              >
                <b>{image.name}</b>
                <span className={`lb-status is-${image.status}`}>
                  {STATUS[image.status]}
                  {image.status !== "new" && `, ${image.box_count} khung`}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </aside>

      <main className="lb-work">
        <div className="lb-toolbar">
          <div className="lb-zoom" role="group" aria-label="Phóng to">
            {ZOOMS.map((value) => (
              <button key={value} type="button" aria-pressed={zoom === value} onClick={() => setZoom(value)}>
                {value * 100}%
              </button>
            ))}
          </div>
          <button type="button" disabled={!history.length || busy} onClick={undo}>
            Hoàn tác
          </button>
          <button type="button" disabled={selected === null || busy} onClick={remove}>
            Xóa khung
          </button>
          <p className={`lb-message${message?.isError ? " is-error" : ""}`} role="status">
            {message?.text ?? (dirty ? "Có thay đổi chưa lưu" : "")}
          </p>
          <button type="button" disabled={!doc || !dirty || busy} onClick={() => save(false)}>
            Lưu nháp
          </button>
          <button type="button" className="lb-primary" disabled={!doc || busy} onClick={() => save(true)}>
            Duyệt
          </button>
        </div>
        {doc && (
          <div className="lb-panes">
            <figure>
              <figcaption>Ảnh kiểm tra: kéo chuột để vẽ khung</figcaption>
              <div ref={left} className="lb-scroll" onScroll={() => syncScroll(left, right)}>
                <BoxCanvas
                  src={imageUrl(doc.name, "photo")}
                  size={doc}
                  zoom={zoom}
                  boxes={boxes}
                  selected={selected}
                  onSelect={select}
                  onCreate={(box) => {
                    edit([...boxes, { ...box, class_id: classId }]);
                    setSelected(boxes.length);
                  }}
                  onChange={(index, box) => edit(boxes.map((old, i) => (i === index ? box : old)))}
                />
              </div>
            </figure>
            <figure>
              <figcaption>Bảng tốt cùng loại</figcaption>
              <div ref={right} className="lb-scroll" onScroll={() => syncScroll(right, left)}>
                <img
                  className="lb-reference"
                  src={imageUrl(doc.name, "reference")}
                  width={doc.width * zoom}
                  height={doc.height * zoom}
                  alt={`Bảng tốt cùng loại với ${doc.name}`}
                />
              </div>
            </figure>
          </div>
        )}
      </main>

      <aside className="lb-classes" aria-label="Loại lỗi">
        <h2>
          Loại lỗi <span>phím 1 đến 6</span>
        </h2>
        <div className="lb-class-list">
          {classes.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`lb-class-${item.id}`}
              aria-pressed={item.id === classId}
              onClick={() => pickClass(item.id)}
            >
              <i>{item.id}</i>
              <span>
                {item.vi} <span lang="zh-Hans">({item.zh})</span>
              </span>
            </button>
          ))}
        </div>
        {current && (
          <section className="lb-guide">
            <img src={exampleUrl(current.id)} alt={`Ví dụ ${current.vi}: trên là bảng tốt, dưới là bảng lỗi`} />
            <p className="lb-hint">Hàng trên: bảng tốt. Hàng dưới: có lỗi.</p>
            <h3>Dấu hiệu nhận ra</h3>
            <p>{current.signs || "Chưa viết"}</p>
            <h3>Dễ nhầm với</h3>
            <p>{current.confused_with || "Chưa viết"}</p>
          </section>
        )}
      </aside>
    </div>
  );
}
