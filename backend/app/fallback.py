"""Detector de contornos para testes e para quando os pesos do YOLO não estão disponíveis.

Não baixa arquivos e não importa a Ultralytics. As caixas marcam regiões claras
separadas do fundo; a classe é sempre ``object``.
"""

from __future__ import annotations

import cv2
import numpy as np

from app.labels import label_pt


def _iou(left: dict, right: dict) -> float:
    x1 = max(left["x1"], right["x1"])
    y1 = max(left["y1"], right["y1"])
    x2 = min(left["x2"], right["x2"])
    y2 = min(left["y2"], right["y2"])
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    if intersection == 0:
        return 0.0
    area_left = (left["x2"] - left["x1"]) * (left["y2"] - left["y1"])
    area_right = (right["x2"] - right["x1"]) * (right["y2"] - right["y1"])
    union = area_left + area_right - intersection
    if union <= 0:
        return 0.0
    return intersection / union


def detect_contours(image_bgr: np.ndarray, confidence: float) -> list[dict]:
    height, width = image_bgr.shape[:2]
    if height < 8 or width < 8:
        return []

    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    if float(gray.std()) < 4.0:
        return []

    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, mask = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if float((mask > 0).mean()) > 0.55:
        mask = cv2.bitwise_not(mask)

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    min_area = max(80.0, 0.003 * height * width)
    max_area = 0.75 * height * width
    found: list[dict] = []
    for contour in contours:
        x, y, box_width, box_height = cv2.boundingRect(contour)
        area = float(box_width * box_height)
        if area < min_area or area > max_area or box_width < 8 or box_height < 8:
            continue
        extent = float(cv2.contourArea(contour)) / area
        if extent < 0.25:
            continue
        score = round(min(0.96, 0.34 + 0.58 * min(extent, 1.0)), 4)
        if score < confidence:
            continue
        found.append(
            {
                "class_id": -1,
                "class_name": "object",
                "label_pt": label_pt("object"),
                "score": score,
                "box": {
                    "x1": int(x),
                    "y1": int(y),
                    "x2": int(x + box_width),
                    "y2": int(y + box_height),
                },
            }
        )

    found.sort(key=lambda item: item["score"], reverse=True)
    kept: list[dict] = []
    for candidate in found:
        if any(_iou(candidate["box"], previous["box"]) > 0.45 for previous in kept):
            continue
        kept.append(candidate)
        if len(kept) == 20:
            break
    return kept
