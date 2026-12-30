from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.domain.models import SCALE, Package


Measure = Annotated[
    int,
    Field(strict=True, gt=0, le=1_000_000),
]


def _scaled(value: int) -> int:
    return value * SCALE


def _scaled(value: float) -> int:
    return int(Decimal(str(value)) * SCALE)


class PackageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int = Field(strict=True, gt=0, le=2**63 - 1)
    width: Measure
    height: Measure
    length: Measure
    weight: Measure

    def to_domain(self) -> Package:
        return Package(
            id=self.id,
            dimensions=(_scaled(self.width), _scaled(self.height), _scaled(self.length)),
            weight=_scaled(self.weight),
        )
