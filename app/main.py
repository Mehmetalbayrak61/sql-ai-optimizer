import asyncio
import logging

from fastapi import FastAPI
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.routes import analyze, connections, execution_plans, health, history


REQUEST_TIMEOUT_SECONDS = 30
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_timeout_middleware(request: Request, call_next):
        try:
            return await asyncio.wait_for(call_next(request), timeout=REQUEST_TIMEOUT_SECONDS)
        except TimeoutError:
            logger.warning("request timed out; method=%s path=%s", request.method, request.url.path)
            return JSONResponse(
                status_code=408,
                content={"detail": f"Request exceeded {REQUEST_TIMEOUT_SECONDS} seconds."},
            )
        except Exception:
            logger.exception("request failed unexpectedly; method=%s path=%s", request.method, request.url.path)
            return JSONResponse(
                status_code=500,
                content={"detail": "Unexpected server error while processing the request."},
            )

    app.include_router(health.router, prefix=settings.api_prefix)
    app.include_router(analyze.router, prefix=settings.api_prefix)
    app.include_router(execution_plans.router, prefix=settings.api_prefix)
    app.include_router(history.router, prefix=settings.api_prefix)
    app.include_router(connections.router, prefix=settings.api_prefix)

    return app


app = create_app()
