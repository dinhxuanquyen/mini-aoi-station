"""Vẽ hình minh họa 12 lỗi bề mặt: trái là bề mặt bình thường, phải là bề mặt có lỗi.

Đây là hình vẽ bằng code, không phải ảnh chụp bảng mạch thật, không dùng để train hay đo.
"""

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from _common import ROOT
from aoi.data.dataset import write_image
from show_samples import CHINESE_FONTS, LATIN_FONTS, load_font

OUT = ROOT / "docs" / "images" / "surface-defects.png"
W, H, TITLE, GAP, COLUMNS = 300, 210, 58, 6, 2
SCALE = 3  # vẽ to rồi thu nhỏ cho nét mịn

MASK, TRACE, BOARD = (20, 96, 58), (38, 128, 80), (196, 178, 128)
COPPER, GOLD, NICKEL, WHITE = (200, 112, 62), (226, 184, 72), (172, 176, 180), (240, 240, 235)
BOX = (230, 40, 40)
FINGERS = [(28 + 50 * i, 70, 62 + 50 * i, 196) for i in range(5)]


class Canvas:
    """Vẽ theo tọa độ của ảnh cuối, tự nhân SCALE."""

    def __init__(self, color):
        self.image = Image.new("RGB", (W * SCALE, H * SCALE), color)
        self.draw = ImageDraw.Draw(self.image)

    def rect(self, box, color, radius=0):
        self.draw.rounded_rectangle([v * SCALE for v in box], radius * SCALE, fill=color)

    def circle(self, x, y, r, color):
        self.draw.ellipse([(x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE], fill=color)

    def line(self, points, color, width):
        self.draw.line(
            [(x * SCALE, y * SCALE) for x, y in points], fill=color, width=round(width * SCALE), joint="curve"
        )

    def polygon(self, points, color):
        self.draw.polygon([(x * SCALE, y * SCALE) for x, y in points], fill=color)

    def text(self, x, y, text, color, size=34):
        self.draw.text((x * SCALE, y * SCALE), text, fill=color, font=load_font(LATIN_FONTS, size * SCALE))

    def blend(self, paint, alpha, blur=0):
        """Phủ một lớp trong mờ do hàm paint vẽ bằng màu trắng lên nền đen."""
        mask = Canvas((0, 0, 0))
        color = paint(mask)
        layer = mask.image.convert("L").filter(ImageFilter.GaussianBlur(blur * SCALE)).point(lambda v: int(v * alpha))
        self.image.paste(Image.new("RGB", self.image.size, color), mask=layer)

    def finish(self):
        return self.image.resize((W, H), Image.LANCZOS)


def blob(cx, cy, rx, ry, seed, points=28, rough=0.22):
    """Đường viền méo ngẫu nhiên quanh một hình bầu dục."""
    rng = random.Random(seed)
    return [
        (cx + rx * k * math.cos(a), cy + ry * k * math.sin(a))
        for a, k in ((2 * math.pi * i / points, 1 + rng.uniform(-rough, rough)) for i in range(points))
    ]


def board(legend=True):
    """Mặt bảng đã phủ lớp chống hàn: đường mạch nằm dưới lớp phủ, hai chân hàn mạ vàng, chữ in trắng."""
    c = Canvas(MASK)
    c.line([(0, 62), (110, 62), (160, 112), (300, 112)], TRACE, 20)
    c.line([(0, 112), (80, 112), (130, 162), (300, 162)], TRACE, 20)
    c.rect((206, 20, 236, 66), GOLD, 3)
    c.rect((252, 20, 282, 66), GOLD, 3)
    if legend:
        c.text(16, 166, "R12", WHITE)
    return c


def fingers():
    """Dãy chân tiếp xúc mạ vàng ở mép bảng."""
    c = Canvas(MASK)
    c.rect((0, 62, W, H), BOARD)
    for x1, y1, x2, y2 in FINGERS:
        c.rect((x1 + 11, 0, x2 - 11, y1 + 6), TRACE)
        c.rect((x1, y1, x2, y2), GOLD, 4)
    return c


def exposed_copper():
    c = board()
    c.polygon(blob(226, 112, 24, 8, 1), COPPER)
    return c, (194, 94, 258, 130)


def mask_peeling():
    c = board()
    hole = blob(96, 90, 50, 40, 5)
    c.polygon([(x + 3, y + 4) for x, y in hole], (10, 56, 34))
    c.polygon(hole, BOARD)
    inside = Canvas((0, 0, 0))
    inside.polygon(hole, WHITE)
    copper = Canvas(BOARD)
    copper.line([(0, 62), (110, 62), (160, 112), (300, 112)], COPPER, 20)
    copper.line([(0, 112), (80, 112), (130, 162), (300, 162)], COPPER, 20)
    c.image.paste(copper.image, mask=inside.image.convert("L"))
    c.line(hole + hole[:1], (120, 190, 150), 1.5)
    return c, (34, 38, 158, 142)


def exposed_nickel():
    c = fingers()
    c.polygon(blob(145, 134, 12, 30, 3), NICKEL)
    return c, (122, 94, 168, 174)


def missing_plating():
    c = fingers()
    c.rect(FINGERS[2], COPPER, 4)
    return c, (122, 64, 168, 202)


def skip_coverage():
    c = board()
    c.line([(170, 103), (296, 103)], COPPER, 3)
    c.line([(170, 121), (296, 121)], COPPER, 3)
    return c, (164, 94, 298, 130)


def blister():
    c = board()
    for x, y, r in ((170, 62, 17), (136, 40, 10), (150, 86, 7)):
        c.circle(x + 2, y + 3, r, (10, 58, 36))
        c.circle(x, y, r, (52, 146, 96))
        c.circle(x - r * 0.3, y - r * 0.35, r * 0.32, (190, 230, 208))
    return c, (118, 22, 194, 100)


def scratch():
    c = board()
    c.line([(42, 30), (110, 74), (186, 140)], (150, 196, 170), 2.5)
    c.line([(54, 28), (128, 78), (192, 130)], (120, 176, 146), 1.2)
    return c, (34, 20, 200, 148)


def oxidation():
    c = fingers()
    for i, (x, y, r) in enumerate(((95, 104, 13), (92, 138, 12), (98, 168, 13), (88, 120, 9))):
        c.blend(lambda m, i=i, x=x, y=y, r=r: m.polygon(blob(x, y, r, r, i), WHITE) or (92, 54, 30), 0.75, blur=2)
    return c, (72, 82, 118, 190)


def contamination():
    c = board()

    def fingerprint(m):
        for k in range(1, 8):
            m.draw.ellipse(
                [v * SCALE for v in (110 - 5 * k, 96 - 7 * k, 110 + 5 * k, 96 + 7 * k)], outline=WHITE, width=5
            )
        return (214, 220, 190)

    c.blend(lambda m: m.polygon(blob(110, 96, 42, 56, 8, rough=0.08), WHITE) or (190, 196, 150), 0.28, blur=3)
    c.blend(fingerprint, 0.6, blur=0.4)
    return c, (62, 34, 158, 158)


def foreign_material():
    c = board()
    path = [(60 + 8 * i, 92 + 30 * math.sin(i / 2.6)) for i in range(14)]
    c.line([(x + 1.5, y + 2) for x, y in path], (8, 48, 30), 3.5)
    c.line(path, (232, 226, 214), 3)
    return c, (52, 54, 172, 130)


def dent():
    c = fingers()
    for x, y, r in ((195, 120, 9), (192, 152, 6)):
        c.circle(x, y, r, (150, 112, 30))
        c.circle(x + 1.5, y + 2, r * 0.8, (246, 214, 120))
        c.circle(x, y, r * 0.55, (196, 152, 48))
    return c, (174, 104, 216, 166)


def double_legend():
    c = board()
    c.text(23, 171, "R12", (170, 196, 180))
    c.text(16, 166, "R12", WHITE)
    return c, (10, 164, 96, 208)


DEFECTS = [  # tên Anh, tên Việt, chữ Trung, phiên âm, nền bình thường, hàm vẽ lỗi
    ("exposed copper", "lộ đồng", "露铜", "lùtóng", board, exposed_copper),
    ("solder mask peeling", "bong lớp phủ", "阻焊脱落", "zǔhàn tuōluò", board, mask_peeling),
    ("exposed nickel", "lộ niken", "露镍", "lùniè", fingers, exposed_nickel),
    ("missing plating", "chân tiếp xúc chưa mạ", "金手指漏镀", "jīnshǒuzhǐ lòudù", fingers, missing_plating),
    ("skip coverage", "phủ sót", "跳印", "tiàoyìn", board, skip_coverage),
    ("blister", "phồng rộp lớp phủ", "阻焊起泡", "zǔhàn qǐpào", board, blister),
    ("scratch", "xước", "刮伤", "guāshāng", board, scratch),
    ("oxidation", "oxy hóa", "氧化", "yǎnghuà", fingers, oxidation),
    ("contamination", "bẩn bề mặt", "污染", "wūrǎn", board, contamination),
    ("foreign material", "dị vật", "异物", "yìwù", board, foreign_material),
    ("dent", "vết lõm", "压痕", "yāhén", fingers, dent),
    ("double legend", "chữ in bị bóng đôi", "字符重影", "zìfú chóngyǐng", board, double_legend),
]


def tile(number, en, vi, zh, pinyin, normal, defect):
    canvas, box = defect()
    bad = canvas.finish()
    good = normal().finish()
    for image in (good, bad):
        ImageDraw.Draw(image).rectangle(box, outline=BOX, width=2)
    out = Image.new("RGB", (2 * W + GAP, TITLE + H), "white")
    draw = ImageDraw.Draw(out)
    latin, bold = load_font(LATIN_FONTS, 16), load_font(LATIN_FONTS, 17)
    chinese = load_font(CHINESE_FONTS, 21)
    draw.text((6, 22), f"{number}. {vi} | {en}", fill="black", font=bold, anchor="ls")
    draw.text((6, 48), zh, fill="black", font=chinese, anchor="ls")
    draw.text((16 + draw.textlength(zh, font=chinese), 48), pinyin, fill="black", font=latin, anchor="ls")
    out.paste(good, (0, TITLE))
    out.paste(bad, (W + GAP, TITLE))
    return out


def main() -> None:
    tiles = [tile(i, *row) for i, row in enumerate(DEFECTS, 1)]
    w, h = tiles[0].size
    rows = math.ceil(len(tiles) / COLUMNS)
    head = 40
    sheet = Image.new("RGB", (COLUMNS * (w + GAP) + GAP, head + rows * (h + GAP)), (90, 90, 90))
    ImageDraw.Draw(sheet).text(
        (GAP, 27),
        "HÌNH VẼ MINH HỌA, KHÔNG PHẢI ẢNH THẬT. Trái: bình thường. Phải: có lỗi.",
        fill="white",
        font=load_font(LATIN_FONTS, 18),
        anchor="ls",
    )
    for i, image in enumerate(tiles):
        sheet.paste(image, (GAP + (i % COLUMNS) * (w + GAP), head + (i // COLUMNS) * (h + GAP)))
    write_image(OUT, np.asarray(sheet)[:, :, ::-1])
    print(f"Đã vẽ {len(tiles)} lỗi vào {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
