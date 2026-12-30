import random

import pytest

from app.catalogue.loader import load_catalogue
from app.core.config import DEFAULT_CATALOGUE
from app.domain.models import SCALE, Package
from app.domain.packer import _OpenBox, pack

CATALOGUE = load_catalogue(DEFAULT_CATALOGUE)


def package(id, width, height, length, weight=1):
    return Package(id, (width * SCALE, height * SCALE, length * SCALE), weight * SCALE)


def names(boxes):
    return [box.box_type.name for box in boxes]


def test_no_packages_need_no_boxes():
    assert pack([], CATALOGUE) == []


def test_small_load_is_downsized():
    boxes = pack([package(1, 10, 10, 10, 5), package(2, 5, 5, 10, 10)], CATALOGUE)
    assert names(boxes) == ["B"]


def test_downsizing_rearranges_the_content():
    boxes = pack([package(i, 75, 75, 75) for i in range(1, 9)], CATALOGUE)
    assert names(boxes) == ["A"]


def test_exact_size_and_weight_limits_are_allowed():
    assert names(pack([package(1, 300, 400, 300, 3000)], CATALOGUE)) == ["C"]


def test_package_is_rotated_to_fit():
    assert len(pack([package(1, 400, 300, 300)], CATALOGUE)) == 1


def test_weight_limit_opens_another_box():
    assert len(pack([package(i, 10, 10, 10, 1000) for i in range(1, 5)], CATALOGUE)) == 2


def test_volume_alone_is_not_enough():
    assert len(pack([package(1, 250, 250, 250), package(2, 250, 250, 250)], CATALOGUE)) == 2


def test_package_that_fits_nowhere_raises():
    with pytest.raises(ValueError):
        pack([package(1, 500, 1, 1)], CATALOGUE)


@pytest.mark.parametrize("seed", range(10))
def test_random_loads_respect_all_constraints(seed, monkeypatch):
    rng = random.Random(seed)  # noqa: S311 - test data only
    items = [
        package(i, *(rng.randint(10, 200) for _ in range(3)), weight=rng.randint(1, 400))
        for i in range(1, 61)
    ]
    created: list[_OpenBox] = []
    original = _OpenBox.__init__

    def record(self, box_type):
        original(self, box_type)
        created.append(self)

    monkeypatch.setattr(_OpenBox, "__init__", record)
    boxes = pack(items, CATALOGUE)

    assert sorted(p.id for box in boxes for p in box.packages) == [p.id for p in items]
    assert all(box.total_weight <= box.box_type.max_weight for box in boxes)
    for open_box in created:
        placed = open_box._placed
        for i, a in enumerate(placed):
            assert all(a[axis + 3] <= open_box.box_type.dimensions[axis] for axis in range(3))
            for b in placed[i + 1 :]:
                assert not all(a[k] < b[k + 3] and b[k] < a[k + 3] for k in range(3))
