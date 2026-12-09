"""Escolhe o motor de detecção e devolve caixas, classes, escores e a imagem anotada."""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import cv2
import numpy as np

from app.annotate import draw_detections, encode_jpeg_data_url
from app.fallback import detect_contours
from app.labels import label_pt

BACKEND_ROOT = Path(__file__).resolve().parents[1]
WEIGHTS_DIR = BACKEND_ROOT / ".cache" / "weights"
DEFAULT_MODEL = "yolo26n.pt"
MAX_SIDE = 1600

_MODEL = None
_MODEL_NAME: str | None = None
_LOCK = threading.Lock()


def configured_mode() -> str:
    mode = os.getenv("DETECTOR", "auto").strip().lower()
    if mode not in {"auto", "yolo", "fallback"}:
        return "auto"
    return mode


def configured_model() -> str:
    name = os.getenv("YOLO_MODEL", DEFAULT_MODEL).strip()
    return name or DEFAULT_MODEL


def configured_device() -> str:
    return os.getenv("YOLO_DEVICE", "cpu").strip() or "cpu"


def limit_long_side(image_bgr: np.ndarray, max_side: int = MAX_SIDE) -> np.ndarray:
    height, width = image_bgr.shape[:2]
    longest = max(height, width)
    if longest <= max_side:
        return image_bgr
    scale = max_side / float(longest)
    resized = cv2.resize(
        image_bgr,
        (max(1, int(round(width * scale))), max(1, int(round(height * scale)))),
        interpolation=cv2.INTER_AREA,
    )
    return resized


def _response(
    image_bgr: np.ndarray,
    detections: list[dict],
    *,
    engine: str,
    model: str,
    device: str,
    inference_ms: float,
    confidence: float,
    notice: str | None,
) -> dict:
    annotated = draw_detections(image_bgr, detections)
    height, width = image_bgr.shape[:2]
    return {
        "engine": engine,
        "model": model,
        "device": device,
        "inference_ms": round(inference_ms, 1),
        "image_width": int(width),
        "image_height": int(height),
        "confidence": confidence,
        "count": len(detections),
        "detections": detections,
        "annotated_image": encode_jpeg_data_url(annotated),
        "notice": notice,
    }


def _fallback_result(image_bgr: np.ndarray, confidence: float, notice: str | None) -> dict:
    started = time.perf_counter()
    detections = detect_contours(image_bgr, confidence)
    elapsed_ms = (time.perf_counter() - started) * 1000
    return _response(
        image_bgr,
        detections,
        engine="fallback",
        model="opencv-contours",
        device="cpu",
        inference_ms=elapsed_ms,
        confidence=confidence,
        notice=notice,
    )


def _load_yolo(model_name: str):
    global _MODEL, _MODEL_NAME
    if _MODEL is not None and _MODEL_NAME == model_name:
        return _MODEL

    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    target = WEIGHTS_DIR / model_name
    allow_download = os.getenv("YOLO_ALLOW_DOWNLOAD", "1").strip() != "0"
    if not target.is_file() and not allow_download:
        raise RuntimeError(
            "Pesos ausentes e YOLO_ALLOW_DOWNLOAD=0. "
            "Weights are missing and YOLO_ALLOW_DOWNLOAD=0."
        )

    try:
        os.environ.setdefault("MPLBACKEND", "Agg")
        from ultralytics import YOLO
    except ImportError as exc:
        raise RuntimeError(
            "Ultralytics não está instalado. Rode pip install -r requirements-ml.txt "
            "ou use DETECTOR=fallback. / Ultralytics is not installed."
        ) from exc

    if target.is_file():
        model = YOLO(str(target))
    else:
        previous = os.getcwd()
        os.chdir(WEIGHTS_DIR)
        try:
            model = YOLO(model_name)
        finally:
            os.chdir(previous)
        if not target.is_file():
            downloaded = WEIGHTS_DIR / model_name
            if not downloaded.is_file():
                raise RuntimeError(
                    f"Não foi possível obter {model_name}. / Could not obtain {model_name}."
                )

    _MODEL = model
    _MODEL_NAME = model_name
    return model


def _yolo_detections(model, image_bgr: np.ndarray, confidence: float, device: str) -> tuple[list[dict], float]:
    started = time.perf_counter()
    results = model.predict(
        source=image_bgr,
        conf=confidence,
        device=device,
        verbose=False,
        imgsz=640,
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    detections: list[dict] = []
    if not results:
        return detections, elapsed_ms

    result = results[0]
    names = result.names or {}
    boxes = result.boxes
    if boxes is None:
        return detections, elapsed_ms

    height, width = image_bgr.shape[:2]
    xyxy = boxes.xyxy.detach().cpu().numpy()
    scores = boxes.conf.detach().cpu().numpy()
    classes = boxes.cls.detach().cpu().numpy()
    for box, score, class_id in zip(xyxy, scores, classes):
        class_index = int(class_id)
        class_name = str(names.get(class_index, class_index))
        x1 = int(np.clip(round(float(box[0])), 0, width - 1))
        y1 = int(np.clip(round(float(box[1])), 0, height - 1))
        x2 = int(np.clip(round(float(box[2])), 0, width - 1))
        y2 = int(np.clip(round(float(box[3])), 0, height - 1))
        if x2 <= x1 or y2 <= y1:
            continue
        score_value = round(float(score), 4)
        if score_value < confidence:
            continue
        detections.append(
            {
                "class_id": class_index,
                "class_name": class_name,
                "label_pt": label_pt(class_name),
                "score": score_value,
                "box": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            }
        )
    detections.sort(key=lambda item: item["score"], reverse=True)
    return detections, elapsed_ms


def run_detection(image_bgr: np.ndarray, confidence: float) -> dict:
    image_bgr = limit_long_side(image_bgr)
    mode = configured_mode()
    if mode == "fallback":
        return _fallback_result(image_bgr, confidence, notice=None)

    model_name = configured_model()
    device = configured_device()
    try:
        with _LOCK:
            model = _load_yolo(model_name)
            detections, elapsed_ms = _yolo_detections(model, image_bgr, confidence, device)
    except Exception as exc:
        if mode == "yolo":
            raise RuntimeError(
                "Falha ao executar o YOLO. Confira o nome do modelo, o dispositivo e a instalação. "
                f"/ YOLO failed to run: {exc.__class__.__name__}."
            ) from exc
        notice = (
            "YOLO indisponível nesta execução; o detector de contornos foi usado. "
            "/ YOLO was unavailable; the contour detector was used."
        )
        return _fallback_result(image_bgr, confidence, notice=notice)

    return _response(
        image_bgr,
        detections,
        engine="yolo",
        model=model_name,
        device=device,
        inference_ms=elapsed_ms,
        confidence=confidence,
        notice=None,
    )
