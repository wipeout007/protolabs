
import logging

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.middleware import RequestContextMiddleware
from app.api.routes import router
from app.catalogue.loader import load_catalogue
from app.core.config import Settings
from app.core.logging import configure_logging
from app.services.packing_service import PackingService

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_logging(settings.log_level)
    catalogue = load_catalogue(settings.catalogue_path)

    app = FastAPI(
        title="Box Packing Service",
        version="1.0.0",
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )
    app.state.packing_service = PackingService(catalogue, settings.max_packages)
    app.include_router(router)
    register_exception_handlers(app)
    app.add_middleware(RequestContextMiddleware, max_body_bytes=settings.max_body_bytes)

    logger.info("Loaded box types: %s", ", ".join(box.name for box in catalogue))
    return app
