/** Vì sao hai kết quả đo không so được với nhau. Trả về null nếu so được. */
export function whyNotComparable(a, b) {
  if (!a || !b) return "Cần đo cả hai model trước khi so.";
  if (a.dataset !== b.dataset) return "Hai model được đo trên hai bộ ảnh khác nhau, nên không so được. Hãy đo lại cả hai.";
  if (a.min_confidence !== b.min_confidence) {
    return `Hai lần đo dùng ngưỡng khác nhau (${a.min_confidence} và ${b.min_confidence}). Hãy đo lại cả hai.`;
  }
  return null;
}

/** Số chưa đo được thì nói thẳng, không hiện 0. */
export const score = (value) => (value === null || value === undefined ? "chưa đo" : value.toFixed(3));

/** Máy chủ lưu giờ UTC, màn hình hiện giờ của máy người xem. */
export const localTime = (utc) =>
  new Date(`${utc}Z`).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
