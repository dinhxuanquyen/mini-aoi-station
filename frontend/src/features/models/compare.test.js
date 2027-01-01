import assert from "node:assert/strict";
import { test } from "node:test";

import { score, whyNotComparable } from "./compare.js";

const measured = { dataset: "val: group44000", min_confidence: 0.25 };

test("chỉ so hai lần đo cùng bộ ảnh và cùng ngưỡng", () => {
  assert.equal(whyNotComparable(measured, { ...measured }), null);
  assert.match(whyNotComparable(measured, null), /đo cả hai/);
  assert.match(whyNotComparable(measured, { ...measured, dataset: "khác" }), /bộ ảnh khác/);
  assert.match(whyNotComparable(measured, { ...measured, min_confidence: 0.4 }), /0.25 và 0.4/);
});

test("điểm 0 thật khác với chưa đo", () => {
  assert.equal(score(0), "0.000");
  assert.equal(score(null), "chưa đo");
});
