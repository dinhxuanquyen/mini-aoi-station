// Tính toán khung lỗi, tách riêng khỏi giao diện để test được bằng node --test.

export const MIN_SIDE = 3;

const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

/** Khung từ hai điểm kéo chuột. Kéo theo hướng nào cũng ra x1 < x2, y1 < y2. */
export function boxFromPoints(a, b, size) {
  const xs = [a.x, b.x].map((v) => clamp(Math.round(v), 0, size.width));
  const ys = [a.y, b.y].map((v) => clamp(Math.round(v), 0, size.height));
  return { x1: Math.min(...xs), y1: Math.min(...ys), x2: Math.max(...xs), y2: Math.max(...ys) };
}

export const isBigEnough = (box) => box.x2 - box.x1 >= MIN_SIDE && box.y2 - box.y1 >= MIN_SIDE;

/** Dời khung, giữ nguyên kích thước và không cho ra ngoài ảnh. */
export function moveBox(box, dx, dy, size) {
  const mx = clamp(Math.round(dx), -box.x1, size.width - box.x2);
  const my = clamp(Math.round(dy), -box.y1, size.height - box.y2);
  return { ...box, x1: box.x1 + mx, x2: box.x2 + mx, y1: box.y1 + my, y2: box.y2 + my };
}

/** Kéo một góc, góc đối diện đứng yên. corner gồm "n" hoặc "s", rồi "w" hoặc "e". */
export function resizeBox(box, corner, point, size) {
  const fixed = { x: corner.includes("w") ? box.x2 : box.x1, y: corner.includes("n") ? box.y2 : box.y1 };
  const next = { ...box, ...boxFromPoints(fixed, point, size) };
  return isBigEnough(next) ? next : box;
}
