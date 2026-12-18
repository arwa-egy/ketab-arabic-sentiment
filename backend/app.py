"""
app.py - KETAB web API + static frontend (FastAPI).

  GET  /health        liveness + model status
  POST /predict       {"text": "..."}  ->  sentiment + confidence
  GET  /model-info    verified model facts + evaluation metrics (for the UI)
  GET  /docs          interactive API docs
  GET  /              the website (frontend/ folder)
"""

import logging
import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from predictor import ArtifactsMissing, InvalidInput, SentimentPredictor

# Windows can map these extensions to wrong types through the registry.
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("image/svg+xml", ".svg")

log = logging.getLogger("ketab")
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
MAX_CHARS = 5000


def error(status: int, code: str, message: str, message_ar: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message, "message_ar": message_ar}},
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.predictor = None
    app.state.load_error = None
    try:
        app.state.predictor = SentimentPredictor()      # loaded ONCE at startup
    except ArtifactsMissing as exc:
        app.state.load_error = str(exc)
        log.error("%s", exc)
    except Exception as exc:                             # keep server up, report in /health
        app.state.load_error = f"{type(exc).__name__}: {exc}"
        log.exception("Model failed to load")
    yield


app = FastAPI(title="KETAB - Arabic Book Review Sentiment", version="1.0.0", lifespan=lifespan)


class PredictRequest(BaseModel):
    text: str


@app.exception_handler(RequestValidationError)
async def bad_request(_: Request, exc: RequestValidationError):
    return error(422, "invalid_request",
                 'Body must be JSON like {"text": "<Arabic review>"}.',
                 "طلب غير صالح: يجب إرسال نص المراجعة في الحقل text.")


@app.middleware("http")
async def no_cache_for_site(request: Request, call_next):
    response = await call_next(request)
    if request.method == "GET" and not request.url.path.startswith("/docs"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/health")
def health():
    p = app.state.predictor
    body = {"status": "ok" if p else "error", "service": "ketab", "model_loaded": p is not None}
    if p is None:
        body["detail"] = app.state.load_error
    return JSONResponse(body, status_code=200 if p else 503)


@app.post("/predict")
def predict(req: PredictRequest):
    p = app.state.predictor
    if p is None:
        return error(503, "model_unavailable", "The model is not loaded. Check the server log.",
                     "النموذج غير محمّل. راجع سجلّ الخادم.")
    if len(req.text) > MAX_CHARS:
        return error(422, "text_too_long", f"Text is longer than {MAX_CHARS} characters.",
                     f"النص أطول من {MAX_CHARS} حرف.")
    try:
        return p.predict(req.text)
    except InvalidInput as exc:
        return error(400 if exc.code == "empty_text" else 422, exc.code, exc.message, exc.message_ar)
    except Exception:
        log.exception("Prediction failed")
        return error(500, "prediction_failed", "Prediction failed unexpectedly.",
                     "حدث خطأ غير متوقع أثناء التحليل.")


@app.get("/model-info")
def model_info():
    p = app.state.predictor
    if p is None:
        return error(503, "model_unavailable", "The model is not loaded.", "النموذج غير محمّل.")
    return p.info()


if not FRONTEND_DIR.is_dir():
    raise RuntimeError(f"Frontend folder not found: {FRONTEND_DIR}")
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
