import asyncio
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.config import settings
from app.core.tcp_client import start_tcp_server
from app.api.routes import router
from app.services.monitoring import metrics_store


class RequestMetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        metrics_store.inc_request()
        try:
            response = await call_next(request)
            if response.status_code >= 400:
                metrics_store.inc_error()
            return response
        except Exception:
            metrics_store.inc_error()
            raise

app = FastAPI(title=settings.APP_NAME)
app.add_middleware(RequestMetricsMiddleware)
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    metrics_store.inc_error()
    return JSONResponse(
        status_code=422,
        content={
            "ok": False,
            "error": "VALIDATION_ERROR",
            "message": "Payload invalide.",
            "details": jsonable_encoder(exc.errors()),
            "path": str(request.url.path),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    metrics_store.inc_error()
    return JSONResponse(
        status_code=500,
        content={
            "ok": False,
            "error": "INTERNAL_SERVER_ERROR",
            "message": "Une erreur interne est survenue.",
            "path": str(request.url.path),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )

@app.get("/health")
def health():
    return {
        "status": "ok",
        "tcp_enabled": settings.ENABLE_TCP_SERVER,
        "tcp_listen_port": settings.TCP_LISTEN_PORT,
    }

@app.on_event("startup")
async def on_startup():
    if not settings.ENABLE_TCP_SERVER:
        app.state.tcp_server = None
        app.state.tcp_task = None
        return

    # Start TCP server in background
    server = await start_tcp_server()
    app.state.tcp_server = server
    app.state.tcp_task = asyncio.create_task(server.serve_forever())

@app.on_event("shutdown")
async def on_shutdown():
    # Stop TCP server
    server = getattr(app.state, "tcp_server", None)
    task = getattr(app.state, "tcp_task", None)
    if task:
        task.cancel()
    if server:
        server.close()
        await server.wait_closed()