"""Chấm một model trên bộ ảnh cố định, để so model cũ với model mới bằng cùng một thước."""

import statistics
import time

import numpy as np

from aoi.data.dataset import CLASS_NAMES, Sample, load_labels, read_gray
from aoi.evaluation.comparison import exercises_ready, score, score_by_class
from aoi.evaluation.coverage import untouched
from aoi.inspection.inspector import Inspector
from aoi.simulation.good_board import make_good_board

SEED = 2024


def check_model(inspector: Inspector, samples: list[Sample], min_confidence: float) -> dict:
    """Trả về số đếm thô và, khi metrics.py đã viết xong, precision và recall.

    Khung có độ tin cậy dưới min_confidence bị bỏ. Khung của B1 không có độ tin cậy nên luôn được tính.
    """
    rng = np.random.default_rng(SEED)
    results, times, good_flagged = [], [], 0

    def find(image, template):
        start = time.perf_counter()
        findings = inspector.find(image, template)
        times.append((time.perf_counter() - start) * 1000)
        return [f.box for f in findings if f.confidence is None or f.confidence >= min_confidence]

    for sample in samples:
        template = read_gray(sample.template_path)
        results.append((load_labels(sample.label_path), find(read_gray(sample.test_path), template)))
        good_flagged += bool(find(make_good_board(template, rng), template))

    missed = [box for labels, found in results for box in untouched(labels, found)]
    classes = {
        class_id: {
            "labels": sum(b.class_id == class_id for labels, _ in results for b in labels),
            "untouched": sum(b.class_id == class_id for b in missed),
            "recall": None,
            "precision": None,
        }
        for class_id in CLASS_NAMES
    }
    report = {
        "images": len(samples),
        "min_confidence": min_confidence,
        "labels": sum(len(labels) for labels, _ in results),
        "found": sum(len(found) for _, found in results),
        "untouched_labels": len(missed),
        "extra_boxes": sum(len(untouched(found, labels)) for labels, found in results),
        "good_images": len(samples),
        "good_images_flagged": good_flagged,
        "median_ms": round(statistics.median(times), 1),
        "precision": None,
        "recall": None,
        "classes": classes,
    }
    if exercises_ready():
        overall = score(results)
        report |= {"precision": overall.precision, "recall": overall.recall}
        knows_class = any(b.class_id for _, found in results for b in found)
        for class_id, scored in score_by_class(results, same_class=knows_class).items():
            classes[class_id]["recall"] = scored.recall
            # Cách so mẫu không biết loại lỗi, nên precision theo loại không có nghĩa.
            classes[class_id]["precision"] = scored.precision if knows_class else None
    return report
