from typing import Annotated

from fastapi import APIRouter, Body, Depends, Request

from app.domain.models import SCALE, PackedBox
from app.schemas.requests import PackageIn
from app.schemas.responses import BoxCountResponse, BoxOut, ErrorResponse
from app.services.packing_service import PackingService

router = APIRouter()


def get_packing_service(request: Request) -> PackingService:
    service: PackingService = request.app.state.packing_service
    return service


def _to_response(box: PackedBox) -> BoxOut:
    weight = box.total_weight
    return BoxOut(
        box_type=box.box_type.name,
        package_ids=sorted(p.id for p in box.packages),
        total_weight=weight // SCALE if weight % SCALE == 0 else weight / SCALE,
    )


@router.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


# A plain "def" so FastAPI runs the CPU-bound packing in a worker thread.
@router.post(
    "/api/v1/shipments/box-count",
    tags=["shipments"],
    response_model=BoxCountResponse,
    responses={code: {"model": ErrorResponse} for code in (400, 413, 422, 500)},
)
def box_count(
    packages: Annotated[list[PackageIn], Body()],
    service: Annotated[PackingService, Depends(get_packing_service)],
) -> BoxCountResponse:
    boxes = service.pack([p.to_domain() for p in packages])
    return BoxCountResponse(box_count=len(boxes), boxes=[_to_response(b) for b in boxes])
