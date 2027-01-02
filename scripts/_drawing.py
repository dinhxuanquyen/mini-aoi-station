"""Vẽ khung và ghép ảnh cho các báo cáo."""

import cv2
import numpy as np

from aoi.data.dataset import read_image

GREEN, RED, ORANGE = (0, 200, 0), (0, 0, 255), (0, 140, 255)


def draw(image, labels=(), found=(), width=800) -> np.ndarray:
    """Xanh lá: nhãn. Đỏ: khung máy báo."""
    pixels = read_image(image.path)
    for boxes, color in ((labels, GREEN), (found, RED)):
        for b in boxes:
            cv2.rectangle(pixels, (b.x1, b.y1), (b.x2, b.y2), color, 4)
    cv2.putText(pixels, image.name, (12, 44), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 255, 255), 3, cv2.LINE_AA)
    return cv2.resize(pixels, (width, width * 3 // 4), interpolation=cv2.INTER_AREA)


def sheet(tiles: list[np.ndarray], columns: int = 2) -> np.ndarray:
    tiles = tiles + [np.zeros_like(tiles[0])] * (-len(tiles) % columns)
    return np.vstack([np.hstack(tiles[i : i + columns]) for i in range(0, len(tiles), columns)])
