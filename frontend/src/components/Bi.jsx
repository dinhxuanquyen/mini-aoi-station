import { TEXT } from "../i18n.js";

/** Một nhãn song ngữ: tiếng Việt trước, tiếng Trung nhỏ hơn theo sau. */
export default function Bi({ k, text }) {
  const [vi, zh] = text ?? TEXT[k] ?? [k, ""];
  return (
    <span className="bi">
      <span>{vi}</span> {zh && <span lang="zh-Hans">{zh}</span>}
    </span>
  );
}
