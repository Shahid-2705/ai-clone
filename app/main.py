import asyncio
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import delete
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import decisions, inference, retrieval  # noqa: F401
from app.access import api
from app.core.config import get_settings
from app.db import Session, Token, migrate
from app.studio import expire

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    migrate()

    def sweep():
        with Session() as db:
            db.execute(delete(Token).where(Token.created <= time.time() - 604800))
            expire(db)

    async def maintenance():
        while True:
            await asyncio.sleep(300)
            await asyncio.to_thread(sweep)

    sweep()
    task = asyncio.create_task(maintenance())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)


@app.get("/docs", include_in_schema=False)
def offline():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Forma API",
        swagger_js_url="/docs/swagger-ui-bundle.js",
        swagger_css_url="/docs/swagger-ui.css",
        swagger_favicon_url="/docs/favicon-32x32.png",
        swagger_ui_parameters={"validatorUrl": None},
    )


@app.get("/docs/{file}", include_in_schema=False)
def assets(file: str):
    if file not in {"swagger-ui-bundle.js", "swagger-ui.css", "favicon-32x32.png"}:
        return JSONResponse({"detail": "Unknown asset"}, 404)
    return FileResponse(
        Path(__file__).resolve().parents[1]
        / "frontend/node_modules/swagger-ui-dist"
        / file
    )


app.include_router(api)
app.include_router(retrieval.router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
origins = [
    f"http://{host}:{port}"
    for host in ("localhost", "127.0.0.1")
    for port in (os.getenv("TWIN_WEB_PORT", "5173"), os.getenv("TWIN_API_PORT", "8000"))
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def protect(request: Request, call_next):
    started = time.perf_counter()
    if request.method in ("POST", "PUT") and "content-length" not in request.headers:
        return JSONResponse({"detail": "Content length required"}, 411)
    if request.headers.get("origin") not in [None, *origins]:
        return JSONResponse({"detail": "Origin blocked"}, 403)
    length = request.headers.get("content-length", "0")
    if len(length) > 12 or not length.isascii() or not length.isdecimal():
        return JSONResponse({"detail": "Invalid body length"}, 400)
    if int(length) > (8500000 if request.url.path.endswith("/documents") else 131072):
        return JSONResponse({"detail": "Upload too large"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "frame-ancestors 'none'; base-uri 'none'; object-src 'none'; connect-src 'self'"
    )
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            {
                "route": getattr(request.scope.get("route"), "path", "unknown"),
                "method": request.method,
                "status": response.status_code,
                "headers_ms": round((time.perf_counter() - started) * 1000, 1),
            }
        )
    )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    e = exc.errors()[0]
    return JSONResponse({"detail": str(e["loc"][-1]) + " · " + e["msg"]}, 422)


@app.get("/health")
@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
