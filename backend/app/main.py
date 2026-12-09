"""API HTTP da Detecta."""

from __future__ import annotations

import os

import cv2
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import __version__
from app.detector import configured_device, configured_mode, configured_model, run_detection

MAX_BYTES = 8 * 1024 * 1024


class BoxModel(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int


class DetectionModel(BaseModel):
    class_id: int
    class_name: str
    label_pt: str
    score: float
    box: BoxModel


class DetectResponse(BaseModel):
    engine: str
    model: str
    device: str
    inference_ms: float
    image_width: int
    image_height: int
    confidence: float
    count: int
    detections: list[DetectionModel]
    annotated_image: str
    notice: str | None = None


class HealthResponse(BaseModel):
    status: str
    version: str
    detector: str
    model: str
    device: str


def _origins() -> list[str]:
    raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    return [item.strip() for item in raw.split(",") if item.strip()]


def create_app() -> FastAPI:
    application = FastAPI(
        title="Detecta",
        version=__version__,
        description="Detecção de objetos com Ultralytics YOLO e fallback em OpenCV.",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @application.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            version=__version__,
            detector=configured_mode(),
            model=configured_model(),
            device=configured_device(),
        )

    @application.get("/")
    def root() -> dict:
        return {
            "name": "Detecta",
            "health": "/health",
            "detect": "/detect",
            "docs": "/docs",
        }

    @application.post("/detect", response_model=DetectResponse)
    async def detect(
        file: UploadFile = File(...),
        confidence: float = Form(0.25),
    ) -> dict:
        if confidence < 0.01 or confidence > 0.99:
            raise HTTPException(
                status_code=422,
                detail=(
                    "A confiança deve ficar entre 0.01 e 0.99. "
                    "/ Confidence must be between 0.01 and 0.99."
                ),
            )
        payload = await file.read()
        if not payload:
            raise HTTPException(
                status_code=400,
                detail="Arquivo vazio. / Empty file.",
            )
        if len(payload) > MAX_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Imagem acima de 8 MB. / Image is larger than 8 MB.",
            )

        decoded = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_COLOR)
        if decoded is None:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Não foi possível ler a imagem. Envie PNG, JPEG ou WebP. "
                    "/ Could not read the image. Send PNG, JPEG or WebP."
                ),
            )
        try:
            return run_detection(decoded, float(confidence))
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    return application


app = create_app()
