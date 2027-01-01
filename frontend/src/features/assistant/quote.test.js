import assert from "node:assert/strict";
import { test } from "node:test";

import { groupByProcedure, markQuotes } from "./quote.js";

const cited = (parts) => parts.filter((p) => p.cited).map((p) => p.text);
const TEXT = "Thay đèn sau 2.000 giờ.\nGhi giờ thay vào sổ (máy).";

test("tô đúng chỗ dù khác chữ hoa và xuống dòng, không mất chữ nào", () => {
  const parts = markQuotes(TEXT, ["2.000 giờ. ghi giờ", "sổ (máy)"]);
  assert.deepEqual(cited(parts), ["2.000 giờ.\nGhi giờ", "sổ (máy)"]);
  assert.equal(parts.map((p) => p.text).join(""), TEXT);
});

test("trích dẫn chồng nhau hoặc không có thì vẫn giữ nguyên đoạn gốc", () => {
  const parts = markQuotes(TEXT, ["Thay đèn sau", "đèn sau 2.000", "không có câu này", ""]);
  assert.equal(parts.map((p) => p.text).join(""), TEXT);
  assert.deepEqual(cited(parts), ["Thay đèn sau", " 2.000"]);
});

test("mục lục gom theo quy trình", () => {
  const groups = groupByProcedure([{ id: "SOP-01#1", title: "A" }, { id: "SOP-01#2", title: "A" }, { id: "SOP-02#1", title: "B" }]);
  assert.deepEqual(groups.map((g) => [g.code, g.sections.length]), [["SOP-01", 2], ["SOP-02", 1]]);
});
