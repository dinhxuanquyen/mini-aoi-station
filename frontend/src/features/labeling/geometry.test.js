import assert from "node:assert/strict";
import { test } from "node:test";

import { boxFromPoints, isBigEnough, moveBox, resizeBox } from "./geometry.js";

const size = { width: 100, height: 50 };
const box = { x1: 10, y1: 10, x2: 30, y2: 20, class_id: 3 };

test("kéo ngược hướng vẫn ra khung đúng chiều, không vượt ảnh", () => {
  assert.deepEqual(boxFromPoints({ x: 40.4, y: 60 }, { x: -5, y: 5 }, size), { x1: 0, y1: 5, x2: 40, y2: 50 });
});

test("bấm nhầm không thành khung", () => {
  assert.equal(isBigEnough(boxFromPoints({ x: 5, y: 5 }, { x: 7, y: 30 }, size)), false);
});

test("dời khung dừng ở mép ảnh và giữ kích thước, loại lỗi", () => {
  assert.deepEqual(moveBox(box, 500, -500, size), { x1: 80, y1: 0, x2: 100, y2: 10, class_id: 3 });
});

test("kéo góc giữ yên góc đối diện", () => {
  assert.deepEqual(resizeBox(box, "nw", { x: 5, y: 2 }, size), { ...box, x1: 5, y1: 2 });
  assert.deepEqual(resizeBox(box, "se", { x: 50, y: 45 }, size), { ...box, x2: 50, y2: 45 });
});

test("kéo góc về sát góc kia thì bỏ qua", () => {
  assert.deepEqual(resizeBox(box, "se", { x: 11, y: 11 }, size), box);
});
