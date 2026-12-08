"""LearnIQ API entrypoint.

Phase 1 only exposes a health check. Business logic stays out of this file:
the database ping lives in database.py.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import check_database

logger = logging.getLogger(__name__)

app = FastAPI(title="LearnIQ API", version="0.1.0")

# Only the configured frontend may call this API from a browser.
# A wildcard origin would let any website read authenticated responses later.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> JSONResponse:
    """Report whether the API process and MySQL are reachable.

    The path is /api/health so it lines up with NEXT_PUBLIC_API_URL,
    which already ends in /api.
    """
    try:
        check_database()
    except Exception as exc:
        # The exception text can contain the database URL, including the
        # password. Log the error type only, and return a fixed message.
        logger.error("Database health check failed: %s", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={
                "detail": "Database unavailable. Check DATABASE_URL and that MySQL is running.",
                "database": "error",
            },
        )

    return JSONResponse(status_code=200, content={"status": "ok", "database": "ok"})
