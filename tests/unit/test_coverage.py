from aoi.data.dataset import Box
from aoi.evaluation.coverage import touches, untouched


def test_touches_needs_shared_area():
    a = Box(0, 0, 10, 10)
    assert touches(a, Box(9, 9, 20, 20))
    assert not touches(a, Box(10, 0, 20, 10))  # chỉ chung cạnh


def test_untouched():
    far = Box(50, 50, 60, 60)
    assert untouched([Box(0, 0, 10, 10), far], [Box(5, 5, 8, 8)]) == [far]
    assert untouched([far], []) == [far]
