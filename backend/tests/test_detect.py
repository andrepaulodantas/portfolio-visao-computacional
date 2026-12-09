import base64
import os

import cv2
import numpy as np
from fastapi.testclient import TestClient

os.environ["DETECTOR"] = "fallback"
os.environ["YOLO_ALLOW_DOWNLOAD"] = "0"

from app.main import app

client = TestClient(app)


def encode_png(image: np.ndarray) -> bytes:
    ok, buffer = cv2.imencode(".png", image)
    assert ok
    return buffer.tobytes()


def synthetic_scene() -> np.ndarray:
    image = np.full((480, 640, 3), (18, 16, 14), dtype=np.uint8)
    cv2.rectangle(image, (60, 40), (200, 320), (240, 240, 240), thickness=-1)
    cv2.rectangle(image, (300, 180), (560, 360), (60, 190, 230), thickness=-1)
    cv2.circle(image, (470, 90), 46, (190, 230, 170), thickness=-1)
    return image


def post_image(image: np.ndarray, confidence: str = "0.25", name: str = "scene.png"):
    return client.post(
        "/detect",
        files={"file": (name, encode_png(image), "image/png")},
        data={"confidence": confidence},
    )


def test_health_uses_fallback_without_loading_weights():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["detector"] == "fallback"
    assert body["device"] == "cpu"


def test_detect_returns_boxes_scores_and_annotated_image():
    response = post_image(synthetic_scene(), "0.25")
    assert response.status_code == 200
    body = response.json()
    assert body["engine"] == "fallback"
    assert body["model"] == "opencv-contours"
    assert body["count"] >= 2
    assert body["inference_ms"] >= 0
    assert body["image_width"] == 640
    assert body["image_height"] == 480
    assert body["annotated_image"].startswith("data:image/jpeg;base64,")

    for detection in body["detections"]:
        assert detection["class_name"] == "object"
        assert detection["label_pt"] == "objeto"
        assert detection["score"] >= 0.25
        box = detection["box"]
        assert 0 <= box["x1"] < box["x2"] <= body["image_width"]
        assert 0 <= box["y1"] < box["y2"] <= body["image_height"]

    encoded = body["annotated_image"].split(",", 1)[1]
    decoded = cv2.imdecode(np.frombuffer(base64.b64decode(encoded), dtype=np.uint8), cv2.IMREAD_COLOR)
    assert decoded is not None
    assert decoded.shape[1] == 640
    assert decoded.shape[0] == 480


def test_high_confidence_filters_contour_detections():
    response = post_image(synthetic_scene(), "0.99")
    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_blank_image_has_no_detections():
    blank = np.zeros((480, 640, 3), dtype=np.uint8)
    response = post_image(blank, "0.20")
    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_rejects_non_image_and_empty_file():
    rejected = client.post(
        "/detect",
        files={"file": ("notas.txt", b"nao e imagem", "text/plain")},
        data={"confidence": "0.25"},
    )
    assert rejected.status_code == 400

    empty = client.post(
        "/detect",
        files={"file": ("vazio.png", b"", "image/png")},
        data={"confidence": "0.25"},
    )
    assert empty.status_code == 400


def test_rejects_confidence_out_of_range():
    response = post_image(synthetic_scene(), "1.4")
    assert response.status_code == 422


def test_fallback_path_does_not_import_ultralytics():
    import sys

    sys.modules.pop("ultralytics", None)
    response = post_image(synthetic_scene(), "0.30")
    assert response.status_code == 200
    assert response.json()["engine"] == "fallback"
    assert "ultralytics" not in sys.modules
