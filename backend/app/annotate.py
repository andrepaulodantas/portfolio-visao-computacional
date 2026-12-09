"""Desenha caixas e rótulos sobre uma cópia da imagem."""

from __future__ import annotations

import base64

import cv2
import numpy as np

AMBER_BGR = (60, 162, 230)
INK_BGR = (20, 16, 12)


def draw_detections(image_bgr: np.ndarray, detections: list[dict]) -> np.ndarray:
    canvas = image_bgr.copy()
    height, width = canvas.shape[:2]
    scale = max(0.45, min(width, height) / 900.0)
    thickness = max(2, int(round(scale * 2)))
    font = cv2.FONT_HERSHEY_SIMPLEX

    for detection in detections:
        box = detection["box"]
        x1 = int(box["x1"])
        y1 = int(box["y1"])
        x2 = int(box["x2"])
        y2 = int(box["y2"])
        cv2.rectangle(canvas, (x1, y1), (x2, y2), AMBER_BGR, thickness)

        text = f"{detection['class_name']} {detection['score']:.2f}"
        (text_width, text_height), baseline = cv2.getTextSize(text, font, scale, max(1, thickness - 1))
        text_thickness = max(1, thickness - 1)
        top = y1 - text_height - baseline - 6
        if top < 0:
            top = min(y1 + 2, height - text_height - baseline - 4)
        left = max(0, min(x1, width - text_width - 8))
        bottom = min(height - 1, top + text_height + baseline + 6)
        cv2.rectangle(
            canvas,
            (left, max(0, top)),
            (min(width - 1, left + text_width + 8), bottom),
            AMBER_BGR,
            -1,
        )
        cv2.putText(
            canvas,
            text,
            (left + 4, max(text_height + 2, top + text_height + 2)),
            font,
            scale,
            INK_BGR,
            text_thickness,
            cv2.LINE_AA,
        )
    return canvas


def encode_jpeg_data_url(image_bgr: np.ndarray, quality: int = 85) -> str:
    ok, buffer = cv2.imencode(".jpg", image_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise RuntimeError("Falha ao codificar a imagem anotada. / Failed to encode the annotated image.")
    payload = base64.b64encode(buffer.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{payload}"
