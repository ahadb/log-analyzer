import sys
import logging
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.api.routers import router
from app.core.cache import redis_client

logger = logging.getLogger(__name__)

if sys.version_info < (3, 12):
    sys.exit("Requires Python 3.12 or higher")

app = FastAPI(title="Web Log Analyzer", version="1.0.0")
app.include_router(router, prefix="/api")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Global exception handler for unexpected errors.
    HTTPExceptions are passed through to FastAPI's default handler.
    """
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred. Please try again later."
        },
    )


@app.get("/")
async def root():
    return {
        "name": "Web Log Analyzer API",
        "version": "1.0.0",
        "endpoints": {
            "analyze": "POST /api/analyze",
            "health": "GET /health",
            "docs": "GET /docs",
        },
    }


@app.get("/health", tags=["system"])
async def health_check():
    """
    System health endpoint, light-weight and always good to have
    Verifies app startup and Redis connectivity.
    """
    try:
        redis_client.ping()
        return {"status": "ok", "redis": "connected"}
    except Exception as e:
        return {"status": "degraded", "redis": f"error: {str(e)}"}


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
