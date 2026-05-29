from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .routes import campaigns
from .middleware.error_handler import http_exception_handler, generic_exception_handler
from .config import settings
from fastapi.responses import JSONResponse
import time
import logging

logger = logging.getLogger("uvicorn")

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} completed_in={process_time:.3f} status_code={response.status_code}")
    return response


app.include_router(campaigns.router)


@app.get("/api/schema")
def api_schema():
    return {"info": "OpenAPI schema available at /openapi.json"}
