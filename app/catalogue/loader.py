
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from app.domain.models import SCALE, BoxType


class _BoxEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    length: int = Field(gt=0)
    max_weight: int = Field(gt=0)


_ENTRIES = TypeAdapter(list[_BoxEntry])


def load_catalogue(path: Path) -> tuple[BoxType, ...]:
    entries = _ENTRIES.validate_json(path.read_bytes())
    if not entries:
        raise ValueError("Box catalogue is empty")
    if len({entry.name for entry in entries}) != len(entries):
        raise ValueError("Box contains duplicate names")
    return tuple(
        BoxType(
            name=entry.name,
            dimensions=(entry.width * SCALE, entry.height * SCALE, entry.length * SCALE),
            max_weight=entry.max_weight * SCALE,
        )
        for entry in entries
    )
