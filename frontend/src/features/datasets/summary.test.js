import assert from "node:assert/strict";
import { test } from "node:test";

import { countProblems, summary } from "./summary.js";

test("ảnh vừa mờ vừa tối được đếm ở cả hai loại", () => {
  const flagged = [{ problems: ["blurry", "dark"] }, { problems: ["dark"] }];
  assert.deepEqual(countProblems(flagged), [["blurry", 1], ["dark", 2]]);
});

test("tập sạch và tập rỗng có câu khác nhau", () => {
  const clean = { flagged: [], pairs: [], overlap: [] };
  assert.equal(summary({ ...clean, count: 3 }), "3 ảnh, không thấy vấn đề gì");
  assert.equal(summary({ ...clean, count: 0 }), "không có ảnh nào");
});

test("chỉ kể những mục có vấn đề", () => {
  assert.equal(summary({ count: 9, flagged: [{}], pairs: [], overlap: [{}, {}] }), "9 ảnh, 1 ảnh có vấn đề, 2 cặp trùng với tập chấm điểm");
});
