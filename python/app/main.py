from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import exceptions
from app.dependencies import get_settings
from app.routers import review, health, handoff
from app.utils import create_trace_id
from config.logging import configure_logging

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    yield

app = FastAPI(title="AI Code Review Sentinel AI Layer", lifespan=lifespan)
app.include_router(review.router, prefix="/ai", tags=["review"])
app.include_router(health.router, prefix="/ai", tags=["health"])
app.include_router(handoff.router, prefix="/ai", tags=["handoff"])

@app.middleware("http")
async def trace_middleware(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-Id") or create_trace_id()
    request.state.trace_id = trace_id
    response = await call_next(request)
    response.headers["X-Trace-Id"] = trace_id
    return response

@app.exception_handler(exceptions.ServiceError)
async def service_error_handler(request: Request, exc: exceptions.ServiceError):
    trace_id = getattr(request.state, "trace_id", None)
    return JSONResponse(
        status_code=exc.status_code,
        content={"errorCode": "PY001", "message": exc.detail.get("message"), "traceId": trace_id},
    )
