import base64

import cv2
import numpy as np

from app.models.domain import Detection

COLORS = {
    "router": (255, 120, 50),
    "switch": (50, 200, 100),
    "pc": (100, 150, 255),
    "server": (200, 100, 255),
    "connection": (180, 180, 180),
}


def draw_detections(image_bgr: np.ndarray, detections: list[Detection]) -> str:
    img = image_bgr.copy()
    for det in detections:
        color = COLORS.get(det.class_name, (255, 255, 0))
        x1, y1, x2, y2 = int(det.bbox.x1), int(det.bbox.y1), int(det.bbox.x2), int(det.bbox.y2)
        cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
        label = f"{det.class_name} {det.confidence:.2f}"
        cv2.putText(img, label, (x1, max(y1 - 5, 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
    _, buf = cv2.imencode(".png", img)
    return base64.b64encode(buf).decode("ascii")
