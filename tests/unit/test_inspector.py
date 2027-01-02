import pytest

from aoi.data.dataset import Box, LabeledImage, read_image
from aoi.evaluation.coverage import touches
from aoi.evaluation.model_check import Inspected, check_model, summarize
from aoi.inspection.finding import Finding
from aoi.inspection.inspector import GoldenSetInspector


@pytest.fixture(scope="module")
def inspector(tiny_visa, golden_model, tmp_path_factory):
    folder = tmp_path_factory.mktemp("golden")
    golden_model.save(folder / "pcb1.npz")
    return GoldenSetInspector(folder, tiny_visa.root / "boards.json", tiny_visa.root)


def test_finds_the_defect_without_naming_it(inspector, tiny_visa):
    bad, good = (next(i for i in tiny_visa.labeled("line") if i.is_good is kind) for kind in (False, True))
    [finding] = inspector.find(read_image(bad.path), "pcb1")
    assert touches(finding.box, bad.boxes[0])
    assert finding.box.class_id == 0 and 0.5 < finding.confidence < 1
    assert inspector.find(read_image(good.path), "pcb1") == []


def test_needs_to_know_the_board_type(inspector, tiny_visa):
    with pytest.raises(ValueError):
        inspector.find(read_image(tiny_visa.labeled("line")[0].path), None)


def test_missing_golden_file_is_named(tiny_visa, tmp_path):
    with pytest.raises(FileNotFoundError, match="pcb1.npz"):
        GoldenSetInspector(tmp_path, tiny_visa.root / "boards.json", tiny_visa.root)


def test_check_model_on_real_good_and_bad_photos(inspector, tiny_visa):
    report = check_model(inspector, tiny_visa.labeled("compare"), 0.25)
    assert (report["bad_images"], report["bad_images_caught"]) == (1, 1)
    assert (report["good_images"], report["good_images_flagged"]) == (2, 0)
    assert report["untouched_labels"] == 0 and report["classes"][1]["precision"] is None


LABEL, IGNORED, FAR = Box(0, 0, 10, 10, 1), Box(50, 50, 60, 60), Box(80, 80, 90, 90, 2)


def test_thresholds_ignored_areas_and_failed_photos(tmp_path):
    def result(boxes=(), ignored=(), findings=(), failed=False):
        image = LabeledImage("a", tmp_path, "pcb1", tuple(boxes), tuple(ignored))
        return Inspected(image, [Finding(b, c) for b, c in findings], 1.0, failed)

    report = summarize(
        [
            result([LABEL], [IGNORED], [(LABEL, 0.9), (Box(51, 51, 59, 59, 2), 0.9), (FAR, 0.1)]),
            result(failed=True),
            result(findings=[(FAR, 0.5)]),
            result(),
        ],
        min_confidence=0.25,
    )
    assert (report["found"], report["extra_boxes"]) == (2, 1)  # khung ở vùng bỏ qua và khung 0.1 không tính
    assert (report["precision"], report["recall"]) == (0.5, 1.0)
    assert (report["good_images"], report["good_images_flagged"], report["failed_images"]) == (3, 2, 1)
