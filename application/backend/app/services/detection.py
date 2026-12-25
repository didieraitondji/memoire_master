from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np

from app.config import settings
from app.models.domain import BoundingBox, Detection

logger = logging.getLogger(__name__)

EQUIPMENT_CLASSES = {"router", "switch", "pc", "server"}
COCO_FALLBACK = {
    "laptop": "pc",
    "tv": "server",
    "mouse": "pc",
    "keyboard": "pc",
    "cell phone": "pc",
    "monitor": "server",
}


def _iou(a: BoundingBox, b: BoundingBox) -> float:
    ix1, iy1 = max(a.x1, b.x1), max(a.y1, b.y1)
    ix2, iy2 = min(a.x2, b.x2), min(a.y2, b.y2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    union = a.w * a.h + b.w * b.h - inter
    return inter / union if union > 0 else 0.0


def _nms(detections: list[Detection], iou_thresh: float = 0.35) -> list[Detection]:
    ordered = sorted(detections, key=lambda d: d.bbox.w * d.bbox.h, reverse=True)
    kept: list[Detection] = []
    for det in ordered:
        if any(_iou(det.bbox, other.bbox) > iou_thresh for other in kept):
            continue
        kept.append(det)
    return kept


def _classify_roi(roi: np.ndarray, width: int, height: int) -> str:
    aspect = width / max(height, 1)
    if roi.size == 0:
        return "pc"
    h, w = roi.shape[:2]
    inner = roi[h // 5 : max(h // 5 + 1, 4 * h // 5), w // 5 : max(w // 5 + 1, 4 * w // 5)]
    sample = inner if inner.size else roi
    hsv = cv2.cvtColor(sample, cv2.COLOR_BGR2HSV)
    mean_h, mean_s, _mean_v = hsv.reshape(-1, 3).mean(axis=0)
    if mean_s > 35:
        if 95 <= mean_h <= 135:
            return "router"
        if 35 <= mean_h <= 94:
            return "switch"
        if mean_h <= 20 or mean_h >= 160:
            return "pc"
    if aspect > 1.8:
        return "switch"
    if aspect < 0.65:
        return "server"
    return "pc"


class DetectionService:
    def __init__(self) -> None:
        self._model = None
        self.mode = "heuristic"
        self._load_model()

    def _load_model(self) -> None:
        if settings.skip_yolo:
            logger.info("SKIP_YOLO actif — détection heuristique OpenCV")
            return
        try:
            from ultralytics import YOLO

            path = settings.yolo_model_path.strip()
            if path and Path(path).is_file():
                self._model = YOLO(path)
                self.mode = "custom"
                logger.info("Modèle YOLO chargé: %s", path)
            else:
                self._model = YOLO("yolov8n.pt")
                self.mode = "coco"
                logger.info("Modèle YOLO COCO par défaut (yolov8n.pt)")
        except Exception as exc:  # noqa: BLE001
            logger.warning("YOLO indisponible (%s) — mode heuristique OpenCV", exc)
            self._model = None
            self.mode = "heuristic"

    def detect(self, image_bgr: np.ndarray) -> list[Detection]:
        if self._model is not None:
            yolo_dets = self._detect_yolo(image_bgr)
            if yolo_dets:
                return yolo_dets
            logger.info("YOLO n'a rien trouvé — repli heuristique")
        return self._detect_heuristic(image_bgr)

    def _detect_yolo(self, image_bgr: np.ndarray) -> list[Detection]:
        results = self._model(image_bgr, conf=settings.conf_threshold, verbose=False)
        detections: list[Detection] = []
        names = results[0].names
        for box in results[0].boxes:
            cls_id = int(box.cls[0])
            raw_name = names[cls_id]
            if self.mode == "custom":
                class_name = raw_name if raw_name in EQUIPMENT_CLASSES else None
            else:
                class_name = COCO_FALLBACK.get(raw_name)
            if class_name is None:
                continue
            xyxy = box.xyxy[0].tolist()
            detections.append(
                Detection(
                    class_name=class_name,
                    confidence=float(box.conf[0]),
                    bbox=BoundingBox(xyxy[0], xyxy[1], xyxy[2], xyxy[3]),
                )
            )
        return detections

    def _detect_heuristic(self, image_bgr: np.ndarray) -> list[Detection]:
        """Blobs colorés / non blancs — adapté aux schémas Packet Tracer et aux figures de démo."""
        h, w = image_bgr.shape[:2]
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)

        _, inv = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY_INV)
        sat_mask = cv2.threshold(hsv[:, :, 1], 35, 255, cv2.THRESH_BINARY)[1]
        mask = cv2.bitwise_or(inv, sat_mask)

        # Retirer les câbles (traits fins) avant de fusionner les icônes
        open_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, open_k, iterations=1)
        close_k = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, close_k, iterations=1)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        min_area = max(500.0, w * h * 0.002)
        max_area = w * h * 0.18

        raw: list[Detection] = []
        for cnt in contours:
            x, y, bw, bh = cv2.boundingRect(cnt)
            area = bw * bh
            if area < min_area or area > max_area:
                continue
            if bw > w * 0.85 or bh > h * 0.85:
                continue
            if bw > 4 * bh or bh > 4 * bw:
                continue
            fill = cv2.contourArea(cnt) / max(area, 1)
            if fill < 0.35:
                continue
            roi = image_bgr[y : y + bh, x : x + bw]
            kind = _classify_roi(roi, bw, bh)
            raw.append(
                Detection(
                    class_name=kind,
                    confidence=0.62,
                    bbox=BoundingBox(float(x), float(y), float(x + bw), float(y + bh)),
                )
            )

        return _nms(raw)


_detection_service: DetectionService | None = None


def get_detection_service() -> DetectionService:
    global _detection_service
    if _detection_service is None:
        _detection_service = DetectionService()
    return _detection_service
