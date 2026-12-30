from dataclasses import dataclass

SCALE = 1000

Dimensions = tuple[int, int, int]  # width, height, length


"""Assuming dimensions will be always in int instead of float"""
@dataclass(frozen=True, slots=True)
class Package:
    id: int
    dimensions: Dimensions
    weight: int


@dataclass(frozen=True, slots=True)
class BoxType:
    name: str
    dimensions: Dimensions
    max_weight: int

    @property
    def volume(self) -> int:
        width, height, length = self.dimensions
        return width * height * length

    def fits_alone(self, package: Package) -> bool:
        """True if the package can go into an empty box in some 90-degree rotation."""
        if package.weight > self.max_weight:
            return False
        return all(
            side <= limit
            for side, limit in zip(sorted(package.dimensions), sorted(self.dimensions), strict=True)
        )


@dataclass(frozen=True, slots=True)
class PackedBox:
    box_type: BoxType
    packages: tuple[Package, ...]

    @property
    def total_weight(self) -> int:
        return sum(package.weight for package in self.packages)
