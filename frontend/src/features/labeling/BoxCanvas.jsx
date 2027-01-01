import { useRef, useState } from "react";

import { boxFromPoints, isBigEnough, moveBox, resizeBox } from "./geometry.js";

const CORNERS = ["nw", "ne", "sw", "se"];

/** Ảnh kiểm tra, vẽ và sửa khung bằng chuột. Khung tính theo pixel của ảnh gốc, không phụ thuộc mức phóng to. */
export default function BoxCanvas({ src, size, zoom, boxes, selected, onSelect, onCreate, onChange }) {
  const svg = useRef(null);
  const [drag, setDrag] = useState(null);

  const toImage = (event) => {
    const rect = svg.current.getBoundingClientRect();
    return { x: (event.clientX - rect.left) / zoom, y: (event.clientY - rect.top) / zoom };
  };

  const start = (event, action) => {
    if (event.button !== 0) return;
    event.stopPropagation();
    svg.current.setPointerCapture(event.pointerId);
    setDrag({ ...action, from: toImage(event), preview: null });
  };

  const move = (event) => {
    if (!drag) return;
    const point = toImage(event);
    let preview;
    if (drag.type === "draw") preview = boxFromPoints(drag.from, point, size);
    else if (drag.type === "move") preview = moveBox(boxes[drag.index], point.x - drag.from.x, point.y - drag.from.y, size);
    else preview = resizeBox(boxes[drag.index], drag.corner, point, size);
    setDrag({ ...drag, preview });
  };

  const finish = () => {
    if (!drag) return;
    const { type, index, preview } = drag;
    setDrag(null);
    if (type === "draw") {
      if (preview && isBigEnough(preview)) onCreate(preview);
      else onSelect(null);
    } else if (preview && ["x1", "y1", "x2", "y2"].some((key) => preview[key] !== boxes[index][key])) {
      onChange(index, preview);
    }
  };

  const handle = 8 / zoom;
  return (
    <svg
      ref={svg}
      className="lb-canvas"
      width={size.width * zoom}
      height={size.height * zoom}
      viewBox={`0 0 ${size.width} ${size.height}`}
      onPointerDown={(event) => start(event, { type: "draw" })}
      onPointerMove={move}
      onPointerUp={finish}
      onPointerCancel={() => setDrag(null)}
    >
      <image href={src} width={size.width} height={size.height} />
      {boxes.map((original, index) => {
        const box = drag?.index === index && drag.preview ? drag.preview : original;
        const active = index === selected;
        return (
          <g key={index} className={`lb-box lb-class-${box.class_id}${active ? " is-active" : ""}`}>
            <rect
              x={box.x1}
              y={box.y1}
              width={box.x2 - box.x1}
              height={box.y2 - box.y1}
              onPointerDown={(event) => {
                onSelect(index);
                start(event, { type: "move", index });
              }}
            />
            <text x={box.x1} y={box.y1 > 14 / zoom ? box.y1 - 4 / zoom : box.y2 + 13 / zoom} fontSize={13 / zoom}>
              {box.class_id}
            </text>
            {active &&
              CORNERS.map((corner) => (
                <rect
                  key={corner}
                  className={`lb-handle lb-${corner}`}
                  x={(corner.includes("w") ? box.x1 : box.x2) - handle / 2}
                  y={(corner.includes("n") ? box.y1 : box.y2) - handle / 2}
                  width={handle}
                  height={handle}
                  onPointerDown={(event) => start(event, { type: "resize", index, corner })}
                />
              ))}
          </g>
        );
      })}
      {drag?.type === "draw" && drag.preview && (
        <rect
          className="lb-draft"
          x={drag.preview.x1}
          y={drag.preview.y1}
          width={drag.preview.x2 - drag.preview.x1}
          height={drag.preview.y2 - drag.preview.y1}
        />
      )}
    </svg>
  );
}
