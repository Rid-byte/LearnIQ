"""LearnIQ API entrypoint.

Registers routers and middleware. Business logic stays out of this file.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import check_database
from app.routers import auth as auth_router
from app.routers import coach as coach_router
from app.routers import content as content_router
from app.routers import mastery as mastery_router
from app.routers import quiz as quiz_router

logger = logging.getLogger(__name__)

app = FastAPI(title="LearnIQ API", version="0.5.0")

# Only the configured frontend may call this API from a browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers. All endpoints sit under /api to match NEXT_PUBLIC_API_URL.
# quiz router uses the same /concepts prefix as content; FastAPI merges routes
# by registration order — content's GET /{slug} and quiz's GET /{slug}/quiz
# are distinct and do not conflict.
app.include_router(auth_router.router, prefix="/api")
app.include_router(content_router.router, prefix="/api")
app.include_router(quiz_router.router, prefix="/api")
app.include_router(mastery_router.router, prefix="/api")
app.include_router(coach_router.router, prefix="/api")


@app.get("/api/health")
def health() -> JSONResponse:
    """Report whether the API process and MySQL are reachable."""
    try:
        check_database()
    except Exception as exc:
        logger.error("Database health check failed: %s", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={
                "detail": "Database unavailable. Check DATABASE_URL and that MySQL is running.",
                "database": "error",
            },
        )

    return JSONResponse(status_code=200, content={"status": "ok", "database": "ok"})
