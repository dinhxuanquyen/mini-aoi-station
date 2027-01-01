import { vi, zh } from "../i18n.js";

/** Tên loại lỗi để hiện trên ảnh: tiếng Việt kèm tiếng Trung. Mã 0 là máy không biết loại. */
export function defectLabel(classId, defects) {
  const found = defects.find((item) => item.id === classId);
  return found ? `${found.vi} ${found.zh}` : `${vi("unknownType")} ${zh("unknownType")}`;
}

export function machineLabel(box, defects) {
  const name = defectLabel(box.class_id, defects);
  return box.confidence === null ? name : `${name} ${Math.round(box.confidence * 100)}%`;
}

/** Loại và độ tin cậy của một khung. QC đã chọn loại thì theo QC. */
export function boxLabel(box, defects) {
  return box.review?.class_id ? defectLabel(box.review.class_id, defects) : machineLabel(box, defects);
}

/**
 * Gộp khung của máy và của QC thành danh sách để vẽ. Khung QC đã vẽ lại thì hiện khung của QC.
 * Khung chưa rõ loại chỉ ghi số thứ tự, để chữ không che mất nhau.
 */
export function toMarks(image, defects) {
  const machine = image.boxes.map((box, index) => {
    const place = box.review ?? box;
    const known = box.class_id || box.review?.class_id;
    const label = known ? `${index + 1}. ${boxLabel(box, defects)}` : `${index + 1}`;
    return { id: box.id, x1: place.x1, y1: place.y1, x2: place.x2, y2: place.y2, label, kind: box.review?.action ?? "open" };
  });
  const missed = image.missed.map((box) => ({
    id: `m${box.id}`,
    x1: box.x1,
    y1: box.y1,
    x2: box.x2,
    y2: box.y2,
    label: `${vi("missed")}: ${defectLabel(box.class_id, defects)}`,
    kind: "missed",
  }));
  return [...machine, ...missed];
}
