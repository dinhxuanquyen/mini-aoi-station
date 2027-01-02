"""Chấm một cách kiểm tra trên bộ ảnh cố định, để so model cũ với model mới bằng cùng một thước."""

import statistics
import time
from dataclasses import dataclass

from aoi.data.dataset import LabeledImage, read_image
from aoi.evaluation.comparison import score, score_by_class
from aoi.evaluation.coverage import drop_ignored, untouched
from aoi.inspection.alignment import AlignmentError
from aoi.inspection.finding import Finding
from aoi.inspection.inspector import Inspector


@dataclass(frozen=True)
class Inspected:
    """Mọi khung máy tìm ra trên một ảnh, chưa lọc theo ngưỡng."""

    image: LabeledImage
    findings: list[Finding]
    ms: float
    failed: bool = False  # không căn được ảnh nên không soi


def inspect_all(inspector: Inspector, images: list[LabeledImage]) -> list[Inspected]:
    results = []
    for image in images:
        pixels = read_image(image.path)
        start = time.perf_counter()
        try:
            findings, failed = inspector.find(pixels, image.board), False
        except AlignmentError:
            findings, failed = [], True
        results.append(Inspected(image, findings, (time.perf_counter() - start) * 1000, failed))
    return results


def summarize(results: list[Inspected], min_confidence: float) -> dict:
    """Khung có độ tin cậy dưới min_confidence bị bỏ. Khung không có độ tin cậy thì luôn được tính.

    Ảnh không soi được thì trạm đưa cho người xem, nên ảnh tốt như vậy cũng bị đếm là bị giữ lại.
    """
    pairs, caught, good_flagged = [], 0, 0
    for r in results:
        boxes = [f.box for f in r.findings if f.confidence is None or f.confidence >= min_confidence]
        labels, found = list(r.image.boxes), drop_ignored(boxes, r.image)
        pairs.append((labels, found))
        if labels:
            caught += len(untouched(labels, found)) < len(labels)
        elif r.image.is_good:
            good_flagged += bool(found) or r.failed

    missed = [box for labels, found in pairs for box in untouched(labels, found)]
    knows_class = any(b.class_id for _, found in pairs for b in found)
    overall = score(pairs)
    classes = {
        class_id: {
            "labels": sum(b.class_id == class_id for labels, _ in pairs for b in labels),
            "untouched": sum(b.class_id == class_id for b in missed),
            "recall": scored.recall,
            # B1 không biết loại lỗi, nên precision theo loại không có nghĩa.
            "precision": scored.precision if knows_class else None,
        }
        for class_id, scored in score_by_class(pairs, same_class=knows_class).items()
    }
    return {
        "images": len(results),
        "min_confidence": min_confidence,
        "labels": sum(len(labels) for labels, _ in pairs),
        "found": sum(len(found) for _, found in pairs),
        "untouched_labels": len(missed),
        "extra_boxes": sum(len(untouched(found, labels)) for labels, found in pairs),
        "bad_images": sum(bool(r.image.boxes) for r in results),
        "bad_images_caught": caught,
        "good_images": sum(r.image.is_good for r in results),
        "good_images_flagged": good_flagged,
        "failed_images": sum(r.failed for r in results),
        "median_ms": round(statistics.median(r.ms for r in results), 1),
        "precision": overall.precision,
        "recall": overall.recall,
        "classes": classes,
    }


def check_model(inspector: Inspector, images: list[LabeledImage], min_confidence: float) -> dict:
    return summarize(inspect_all(inspector, images), min_confidence)
