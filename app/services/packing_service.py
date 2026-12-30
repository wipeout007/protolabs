"""Business rules/service class."""

import logging
import time
from collections import Counter
from collections.abc import Sequence

from app.core.exceptions import (
    DuplicatePackageIdError,
    TooManyPackagesError,
    UnpackablePackagesError,
)
from app.domain.models import BoxType, Package, PackedBox
from app.domain.packer import pack

logger = logging.getLogger(__name__)


class PackingService:
    def __init__(self, catalogue: Sequence[BoxType], max_packages: int) -> None:
        self._catalogue = tuple(catalogue)
        self._max_packages = max_packages

    def pack(self, packages: Sequence[Package]) -> list[PackedBox]:
        if len(packages) > self._max_packages:
            raise TooManyPackagesError([{"limit": self._max_packages, "received": len(packages)}])

        duplicates = [i for i, count in Counter(p.id for p in packages).items() if count > 1]
        if duplicates:
            raise DuplicatePackageIdError([{"package_id": i} for i in duplicates])

        unpackable = [
            {"package_id": p.id, "reason": self._rejection_reason(p)}
            for p in packages
            if not any(t.fits_alone(p) for t in self._catalogue)
        ]
        if unpackable:
            raise UnpackablePackagesError(unpackable)

        started = time.perf_counter()
        boxes = pack(packages, self._catalogue)
        logger.info(
            "Packed %d package(s) into %d box(es) in %.1f ms",
            len(packages),
            len(boxes),
            (time.perf_counter() - started) * 1000,
        )
        return boxes

    def _rejection_reason(self, package: Package) -> str:
        if all(package.weight > t.max_weight for t in self._catalogue):
            return "exceeds the weight limit of every box"
        return "no box satisfies both its dimensions and its weight"
