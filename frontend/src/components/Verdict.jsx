import Bi from "./Bi.jsx";

const ICONS = { PASS: "✓", FAIL: "✕", REVIEW: "?" };

/** Kết quả luôn có ký hiệu và chữ, không chỉ dựa vào màu. */
export default function Verdict({ value, size = "" }) {
  return (
    <span className={`verdict is-${value ?? "none"} ${size}`}>
      <i aria-hidden="true">{ICONS[value] ?? "–"}</i>
      <Bi k={value ?? "none"} />
    </span>
  );
}
