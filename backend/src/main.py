from __future__ import annotations

import logging
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
from src.initiatives.router import router as initiatives_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("taganrog-api")

# Create FastAPI application
app = FastAPI(
    title="Taganrog Platform API",
    version="1.0.0",
    root_path=settings.ROOT_PATH
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    form_keys = []
    try:
        form = await request.form()
        form_keys = list(form.keys())
    except Exception:
        logger.exception("Failed to read form data for validation error")

    logger.warning(
        "Validation error on %s: %s; form_keys=%s; content_type=%s",
        request.url.path,
        exc.errors(),
        form_keys,
        request.headers.get("content-type")
    )
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors())})


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(initiatives_router)


# Health check endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Taganrog Platform API", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}
