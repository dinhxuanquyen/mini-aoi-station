import assert from "node:assert/strict";
import { test } from "node:test";

import { hourName, mondayOf, percent } from "./format.js";

test("phần trăm viết theo kiểu Việt Nam, chưa có số thì nói rõ", () => {
  assert.equal(percent(0.1234), "12,3%");
  assert.equal(percent(0), "0,0%");
  assert.equal(percent(null), "chưa đo");
});

test("tên giờ", () => {
  assert.equal(hourName("2027-01-04T09"), "9 giờ, 04/01");
});

test("thứ Hai của tuần, kể cả Chủ nhật và khi qua năm mới", () => {
  assert.equal(mondayOf("2027-01-04T06:00:00"), "2027-01-04");
  assert.equal(mondayOf("2027-01-10"), "2027-01-04");
  assert.equal(mondayOf("2027-01-01"), "2026-12-28");
});
