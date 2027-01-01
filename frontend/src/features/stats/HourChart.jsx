import { useEffect, useRef, useState } from "react";

import { hourName, percent } from "./format.js";

const HEIGHT = 240;
const TOP = 22;
const BOTTOM = 40;
const LEFT = 44;
const PLOT = HEIGHT - TOP - BOTTOM;
const y = (rate) => TOP + PLOT * (1 - rate);

/** Cột bo góc trên, đáy vuông và đứng trên trục. */
const column = (x, width, top) => {
  const bottom = TOP + PLOT;
  const r = Math.min(4, bottom - top);
  return `M${x} ${bottom}V${top + r}q0 ${-r} ${r} ${-r}h${width - 2 * r}q${r} 0 ${r} ${r}V${bottom}z`;
};

export default function HourChart({ hours, selected, onSelect }) {
  const box = useRef(null);
  const [width, setWidth] = useState(800);
  const [hover, setHover] = useState(null);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box.current);
    return () => observer.disconnect();
  }, []);

  const band = Math.min(64, Math.max(26, (width - LEFT - 8) / hours.length));
  const full = LEFT + band * hours.length + 8;
  const bar = Math.min(24, band - 6);
  const at = (index) => LEFT + band * index;
  // Giới hạn đổi theo số bảng mỗi giờ nên là đường bậc thang. Giờ đầu chưa có mức bình thường thì để trống.
  const limit = hours.map((h, i) => (h.limit === null ? "" : `M${at(i)} ${y(h.limit)}h${band}`)).join("");
  const shown = hover === null ? null : hours[hover];

  return (
    <div className="hour-chart" ref={box}>
      <div className="hour-scroll">
        <svg width={full} height={HEIGHT} role="group" aria-label="Tỷ lệ bảng có khung lỗi theo giờ">
          {[0, 0.25, 0.5, 0.75, 1].map((tick) => (
            <g key={tick}>
              <line className="grid" x1={LEFT} x2={full - 8} y1={y(tick)} y2={y(tick)} />
              <text className="axis" x={LEFT - 6} y={y(tick) + 4} textAnchor="end">
                {tick * 100}%
              </text>
            </g>
          ))}
          {hours.map((h, i) => {
            const center = at(i) + band / 2;
            const hour = Number(h.hour.slice(11));
            const showLabel = band >= 30 || i % 2 === 0;
            return (
              <g
                key={h.hour}
                tabIndex="0"
                role="button"
                aria-pressed={h.hour === selected}
                aria-label={`${hourName(h.hour)}: ${h.flagged} trên ${h.boards} bảng có khung lỗi${h.alert ? ", bất thường" : ""}`}
                className={`hour ${h.alert ? "is-alert" : ""} ${h.hour === selected ? "is-selected" : ""}`}
                onPointerEnter={() => setHover(i)}
                onPointerLeave={() => setHover(null)}
                onFocus={() => setHover(i)}
                onBlur={() => setHover(null)}
                onClick={() => onSelect(h.hour)}
                onKeyDown={(event) => event.key === "Enter" && onSelect(h.hour)}
              >
                <rect className="hit" x={at(i)} y={TOP} width={band} height={PLOT + BOTTOM} />
                {h.rate > 0 && <path d={column(center - bar / 2, bar, y(h.rate))} />}
                {h.alert && (
                  <text className="flag" x={center} y={y(h.rate) - 5} textAnchor="middle">
                    ▲
                  </text>
                )}
                {showLabel && (
                  <text className="axis" x={center} y={TOP + PLOT + 16} textAnchor="middle">
                    {hour}h
                  </text>
                )}
                {(i === 0 || hour === 0) && (
                  <text className="axis" x={center} y={TOP + PLOT + 32} textAnchor="middle">
                    {h.hour.slice(8, 10)}/{h.hour.slice(5, 7)}
                  </text>
                )}
              </g>
            );
          })}
          <path className="limit" d={limit} />
        </svg>
      </div>
      <p className="chart-key">
        <span className="key-limit">Giới hạn bình thường</span>
        <span className="key-alert">▲ Vượt giới hạn</span>
      </p>
      {shown && (
        <div className="tooltip" style={{ left: Math.min(at(hover) + band, width - 190) }}>
          <strong>{percent(shown.rate)}</strong> {shown.flagged}/{shown.boards} bảng
          <br />
          {hourName(shown.hour)}
          <br />
          {shown.limit === null
            ? "Chưa đủ dữ liệu để biết mức bình thường"
            : `Bình thường ${percent(shown.baseline)}, giới hạn ${percent(shown.limit)}`}
        </div>
      )}
    </div>
  );
}
