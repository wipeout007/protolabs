
import logging
from bisect import insort
from collections.abc import Sequence
from itertools import permutations

from app.domain.models import BoxType, Dimensions, Package, PackedBox

logger = logging.getLogger(__name__)

Point = tuple[int, int, int]
Cuboid = tuple[int, int, int, int, int, int]  # x1, y1, z1, x2, y2, z2


def _rotations(dimensions: Dimensions) -> tuple[Dimensions, ...]:
    width, height, length = dimensions
    every = permutations((width, height, length), 3)
    return tuple(dict.fromkeys((a, b, c) for a, b, c in every))


class _OpenBox:
    def __init__(self, box_type: BoxType) -> None:
        self.box_type = box_type
        self.packages: list[Package] = []
        self._weight = 0
        self._free_volume = box_type.volume
        self._placed: list[Cuboid] = []
        # Candidate positions, kept bottom-up as (z, y, x). Each maps to its "reach": the
        # free distance along x, y and z, used to skip hopeless positions cheaply.
        self._points: list[Point] = [(0, 0, 0)]
        self._reach: dict[Point, Dimensions] = {(0, 0, 0): box_type.dimensions}

    def try_add(self, package: Package) -> bool:
        width, height, length = package.dimensions
        volume = width * height * length
        if self._weight + package.weight > self.box_type.max_weight or volume > self._free_volume:
            return False

        placement = self._find_placement(package)
        if placement is None:
            return False

        self.packages.append(package)
        self._weight += package.weight
        self._free_volume -= volume
        self._occupy(placement)
        return True

    def _find_placement(self, package: Package) -> Cuboid | None:
        rotations = _rotations(package.dimensions)
        smallest = min(package.dimensions)
        for point in self._points:
            reach_x, reach_y, reach_z = self._reach[point]
            if reach_x < smallest or reach_y < smallest or reach_z < smallest:
                continue
            z, y, x = point
            for width, height, length in rotations:
                if width > reach_x or height > reach_y or length > reach_z:
                    continue
                candidate = (x, y, z, x + width, y + height, z + length)
                if not self._overlaps(candidate):
                    return candidate
        return None

    def _occupy(self, cuboid: Cuboid) -> None:
        """Record a placed package and update the candidate positions."""
        x1, y1, z1, x2, y2, z2 = cuboid
        self._placed.append(cuboid)

        # Drop covered positions and shorten the reach of those facing the new package.
        remaining: list[Point] = []
        for point in self._points:
            z, y, x = point
            if x1 <= x < x2 and y1 <= y < y2 and z1 <= z < z2:
                del self._reach[point]
                continue
            self._reach[point] = self._limit(self._reach[point], (x, y, z), cuboid)
            remaining.append(point)
        self._points = remaining

        for x, y, z in ((x2, y1, z1), (x1, y2, z1), (x1, y1, z2)):
            self._add_point(x, y, z)

    def _add_point(self, x: int, y: int, z: int) -> None:
        max_x, max_y, max_z = self.box_type.dimensions
        point = (z, y, x)
        if x >= max_x or y >= max_y or z >= max_z or point in self._reach:
            return
        reach: Dimensions = (max_x - x, max_y - y, max_z - z)
        for placed in self._placed:
            ox1, oy1, oz1, ox2, oy2, oz2 = placed
            if ox1 <= x < ox2 and oy1 <= y < oy2 and oz1 <= z < oz2:
                return
            reach = self._limit(reach, (x, y, z), placed)
        insort(self._points, point)
        self._reach[point] = reach

    @staticmethod
    def _limit(reach: Dimensions, origin: Point, cuboid: Cuboid) -> Dimensions:
        x, y, z = origin
        x1, y1, z1, x2, y2, z2 = cuboid
        reach_x, reach_y, reach_z = reach
        if y1 <= y < y2 and z1 <= z < z2 and x1 >= x:
            reach_x = min(reach_x, x1 - x)
        if x1 <= x < x2 and z1 <= z < z2 and y1 >= y:
            reach_y = min(reach_y, y1 - y)
        if x1 <= x < x2 and y1 <= y < y2 and z1 >= z:
            reach_z = min(reach_z, z1 - z)
        return reach_x, reach_y, reach_z

    def _overlaps(self, candidate: Cuboid) -> bool:
        x1, y1, z1, x2, y2, z2 = candidate
        # Touching faces do not count as overlap. Recent placements are the likeliest hits.
        return any(
            x1 < ox2 and ox1 < x2 and y1 < oy2 and oy1 < y2 and z1 < oz2 and oz1 < z2
            for ox1, oy1, oz1, ox2, oy2, oz2 in reversed(self._placed)
        )


def _packing_order(package: Package) -> tuple[int, int, int, int]:
    width, height, length = package.dimensions
    return (-width * height * length, -max(package.dimensions), -package.weight, package.id)


def _downsize(box: _OpenBox, catalogue: Sequence[BoxType]) -> PackedBox:
    """Return the box's content in the smallest box type that can take all of it."""
    smaller = sorted(
        (t for t in catalogue if t.volume < box.box_type.volume), key=lambda t: t.volume
    )
    for box_type in smaller:
        trial = _OpenBox(box_type)
        if all(trial.try_add(package) for package in box.packages):
            return PackedBox(box_type, tuple(trial.packages))
    return PackedBox(box.box_type, tuple(box.packages))


def pack(packages: Sequence[Package], catalogue: Sequence[BoxType]) -> list[PackedBox]:
    """Pack all packages. Every package must fit in at least one box type on its own."""
    largest_first = sorted(catalogue, key=lambda t: (t.volume, t.max_weight), reverse=True)
    open_boxes: list[_OpenBox] = []

    for package in sorted(packages, key=_packing_order):
        if any(box.try_add(package) for box in open_boxes):
            continue
        box_type = next((t for t in largest_first if t.fits_alone(package)), None)
        if box_type is None:
            raise ValueError(f"Package {package.id} does not fit in any box type")
        new_box = _OpenBox(box_type)
        new_box.try_add(package)
        open_boxes.append(new_box)
        logger.debug("Opened box %d of type %s", len(open_boxes), box_type.name)

    return [_downsize(box, catalogue) for box in open_boxes]
