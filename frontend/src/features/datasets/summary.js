const ORDER = ["broken", "blank", "blurry", "dark"];

/** Đếm theo loại vấn đề. Một ảnh vừa mờ vừa tối được đếm ở cả hai. */
export function countProblems(flagged) {
  return ORDER.map((problem) => [problem, flagged.filter((i) => i.problems.includes(problem)).length]).filter(
    ([, count]) => count > 0,
  );
}

export function summary({ count, flagged, pairs, overlap }) {
  if (count === 0) return "không có ảnh nào";
  const parts = [
    [flagged.length, "ảnh có vấn đề"],
    [pairs.length, "cặp trùng hoặc gần giống"],
    [overlap.length, "cặp trùng với tập chấm điểm"],
  ].filter(([n]) => n > 0);
  return `${count} ảnh, ${parts.length ? parts.map(([n, name]) => `${n} ${name}`).join(", ") : "không thấy vấn đề gì"}`;
}
