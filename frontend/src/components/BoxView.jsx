import { useEffect, useRef, useState } from "react";

import { boxFromPoints, isBigEnough } from "../features/labeling/geometry.js";

/**
 * Ảnh và các khung. Khung tính theo pixel của ảnh gốc nên luôn đúng chỗ ở mọi mức phóng to.
 * boxes: [{ id, x1, y1, x2, y2, label, kind }]. Có onDraw thì kéo chuột để vẽ khung mới.
 */
export default function BoxView({ src, alt, boxes = [], selected, onSelect, onDraw, zoom = 0, scrollRef, onScroll }) {
  const svg = useRef(null);
  const [size, setSize] = useState(null);
  const [failed, setFailed] = useState(false);
  const [drag, setDrag] = useState(null);

  // Phóng to hoặc chọn khung khác thì đưa khung đang chọn vào giữa tầm nhìn.
  const target = boxes.find((box) => box.id === selected);
  useEffect(() => {
    const view = svg.current?.parentElement;
    if (!zoom || !target || !view) return;
    view.scrollTo(
      ((target.x1 + target.x2) / 2) * zoom - view.clientWidth / 2,
      ((target.y1 + target.y2) / 2) * zoom - view.clientHeight / 2,
    );
  }, [zoom, selected, size]);

  const toImage = (event) => {
    const rect = svg.current.getBoundingClientRect();
    return {
      x: ((event.clientX - rect.left) / rect.width) * size.width,
      y: ((event.clientY - rect.top) / rect.height) * size.height,
    };
  };
  const draft = drag && boxFromPoints(drag.from, drag.to, size);

  const finish = () => {
    if (draft && isBigEnough(draft)) onDraw(draft);
    setDrag(null);
  };

  return (
    <div className={`box-view ${zoom ? "is-zoomed" : ""}`} ref={scrollRef} onScroll={onScroll}>
      {failed && <p className="box-view-error">Không mở được ảnh này</p>}
      {!size && !failed && (
        <img
          className="probe"
          src={src}
          alt=""
          onLoad={(event) => setSize({ width: event.target.naturalWidth, height: event.target.naturalHeight })}
          onError={() => setFailed(true)}
        />
      )}
      {size && (
        <svg
          ref={svg}
          role="img"
          aria-label={alt}
          className={onDraw ? "is-drawing" : ""}
          viewBox={`0 0 ${size.width} ${size.height}`}
          style={zoom ? { width: size.width * zoom, height: size.height * zoom } : undefined}
          onPointerDown={(event) => {
            if (!onDraw || event.button !== 0) return;
            svg.current.setPointerCapture(event.pointerId);
            const point = toImage(event);
            setDrag({ from: point, to: point });
          }}
          onPointerMove={(event) => drag && setDrag({ ...drag, to: toImage(event) })}
          onPointerUp={finish}
          onPointerCancel={() => setDrag(null)}
        >
          <image href={src} width={size.width} height={size.height} />
          {boxes.map((box) => {
            const scale = zoom || 500 / size.width;
            const above = box.y1 > 20 / scale;
            const right = box.x1 > size.width * 0.6;
            return (
              <g
                key={box.id}
                className={`mark is-${box.kind} ${box.id === selected ? "is-selected" : ""}`}
                onClick={() => onSelect?.(box.id)}
              >
                <rect x={box.x1} y={box.y1} width={box.x2 - box.x1} height={box.y2 - box.y1} />
                <text
                  x={right ? box.x2 : box.x1}
                  y={above ? box.y1 - 6 / scale : box.y2 + 16 / scale}
                  textAnchor={right ? "end" : "start"}
                  fontSize={14 / scale}
                >
                  {box.label}
                </text>
              </g>
            );
          })}
          {draft && (
            <rect
              className="draft"
              x={draft.x1}
              y={draft.y1}
              width={draft.x2 - draft.x1}
              height={draft.y2 - draft.y1}
            />
          )}
        </svg>
      )}
    </div>
  );
}
