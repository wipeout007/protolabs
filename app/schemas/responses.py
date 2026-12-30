from typing import Any

from pydantic import BaseModel


class BoxOut(BaseModel):
    box_type: str
    package_ids: list[int]
    total_weight: int | float


class BoxCountResponse(BaseModel):
    box_count: int
    boxes: list[BoxOut]


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[dict[str, Any]]
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorBody
