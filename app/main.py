import time
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from .routes import campaigns
from .middleware.error_handler import http_exception_handler, generic_exception_handler
from .config import settings

logger = logging.getLogger("uvicorn")


@asynccontextmanager
async def lifespan(_):
    from .database import Base, engine
    Base.metadata.create_all(bind=engine)
    yield


limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"],
)

app = FastAPI(
    title=settings.APP_NAME,
    description="Campaign Manager API — OAuth 2.0 A2A (client credentials) with RS256 JWTs.",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    logger.info(
        "%s %s status=%d duration=%.3fs",
        request.method,
        request.url.path,
        response.status_code,
        time.time() - start,
    )
    return response


app.include_router(campaigns.router)

_STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


@app.get("/ui", include_in_schema=False)
def test_ui():
    return FileResponse(str(_STATIC_DIR / "index.html"))


@app.get("/health", tags=["Meta"])
def health():
    return {"status": "ok"}


@app.get("/api/schema", tags=["Meta"])
def api_schema():
    return {"openapi": "/openapi.json", "docs": "/docs", "redoc": "/redoc"}
