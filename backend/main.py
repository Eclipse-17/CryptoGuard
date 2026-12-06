"""CryptoGuard backend (FastAPI). Jalankan:  uvicorn main:app --reload  (dari folder backend/)"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import config
from routes import history_routes, image_routes, text_routes
from services import history_store
from services.errors import CryptoGuardError

logger = logging.getLogger("cryptoguard")


@asynccontextmanager
async def lifespan(app: FastAPI):
    history_store.init_db()
    yield


app = FastAPI(title="CryptoGuard API", version=config.APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=config.CORS_ORIGIN_REGEX,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition", "X-CG-Original-Name", "X-CG-Original-Size",
                    "X-CG-Output-Size", "X-CG-Width", "X-CG-Height", "X-CG-Mode", "X-CG-Format"],
)


@app.middleware("http")
async def guard(request: Request, call_next):
    # Tolak upload raksasa lebih awal (best effort, berdasarkan Content-Length)
    if request.url.path.startswith("/api/image"):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > config.MAX_IMAGE_BYTES + 64 * 1024:
            return JSONResponse(status_code=413, content={"detail": {
                "code": "payload_too_large",
                "message": f"File exceeds the {config.MAX_IMAGE_BYTES // (1024 * 1024)} MB size limit."}})
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(CryptoGuardError)
async def crypto_error_handler(_: Request, exc: CryptoGuardError):
    return JSONResponse(status_code=exc.status_code,
                        content={"detail": {"code": exc.code, "message": exc.message}})


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    # Sengaja TIDAK menyertakan "input" bawaan FastAPI agar password tidak ikut terpantul di response.
    fields = sorted({str(e["loc"][-1]) for e in exc.errors() if e.get("loc")})
    return JSONResponse(status_code=422, content={"detail": {
        "code": "validation_error",
        "message": "Invalid or incomplete input" + (f": {', '.join(fields)}." if fields else ".")}})


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    logger.exception("Unhandled error")  # tanpa body request, jadi password tidak ikut ter-log
    return JSONResponse(status_code=500, content={"detail": {
        "code": "internal_error", "message": "An internal server error occurred."}})


@app.get("/api/health", tags=["system"])
def health():
    try:
        history_store.list_activities(limit=1)
        db = "ok"
    except Exception:
        db = "error"
    return {"status": "ok" if db == "ok" else "degraded", "version": config.APP_VERSION,
            "algorithm": "AES-256-GCM", "kdf": "PBKDF2-HMAC-SHA256",
            "kdf_iterations": config.PBKDF2_ITERATIONS, "database": db,
            "max_image_mb": config.MAX_IMAGE_BYTES // (1024 * 1024)}


app.include_router(text_routes.router)
app.include_router(image_routes.router)
app.include_router(history_routes.router)

# Frontend Stitch disajikan dari origin yang sama (tanpa masalah CORS). Dipasang PALING AKHIR.
if config.FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")
