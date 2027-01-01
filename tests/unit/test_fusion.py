import numpy as np
import pytest

from aoi.inspection.fusion import fuse


def test_channels_are_test_template_and_difference():
    template = np.zeros((60, 60), np.uint8)
    template[20:40, 10:50] = 255
    test = template.copy()
    test[28:32, 25:30] = 0
    fused = fuse(test, template)
    assert fused.shape == (60, 60, 3)
    assert (fused[..., 0] == test).all() and (fused[..., 1] == template).all()
    assert np.count_nonzero(fused[..., 2]) == 20


def test_shifted_template_is_aligned_first():
    template = np.zeros((60, 60), np.uint8)
    template[20:40, 10:50] = 255
    fused = fuse(np.roll(template, (2, -3), axis=(0, 1)), template)
    assert not fused[..., 2].any()


def test_different_sizes_are_rejected():
    with pytest.raises(ValueError):
        fuse(np.zeros((60, 60), np.uint8), np.zeros((60, 61), np.uint8))
