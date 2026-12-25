import time

import cv2
import numpy as np

from app.models.domain import PipelineResult
from app.services.detection import get_detection_service
from app.services.preprocess import preprocess_image
from app.services.preview import draw_detections
from app.services.tikz_generator import TikZGenerator
from app.services.topology import TopologyBuilder, optimize_edge_routing


class ProcessingPipeline:
    def __init__(self) -> None:
        self._detector = get_detection_service()
        self._topology = TopologyBuilder()
        self._tikz = TikZGenerator()

    def run(self, image_bgr: np.ndarray) -> PipelineResult:
        t0 = time.perf_counter()

        t_pre = time.perf_counter()
        preprocessed = preprocess_image(image_bgr)
        preprocess_ms = (time.perf_counter() - t_pre) * 1000

        t_det = time.perf_counter()
        detections = self._detector.detect(preprocessed)
        detection_ms = (time.perf_counter() - t_det) * 1000

        t_topo = time.perf_counter()
        graph = self._topology.build(detections)
        optimize_edge_routing(graph)
        topology_ms = (time.perf_counter() - t_topo) * 1000

        t_gen = time.perf_counter()
        tikz_code, styles_code, standalone_code = self._tikz.generate(graph)
        generation_ms = (time.perf_counter() - t_gen) * 1000

        total_ms = (time.perf_counter() - t0) * 1000
        preview_b64 = draw_detections(image_bgr, detections)

        metrics = {
            "preprocess_time_ms": round(preprocess_ms, 1),
            "detection_time_ms": round(detection_ms, 1),
            "topology_time_ms": round(topology_ms, 1),
            "generation_time_ms": round(generation_ms, 1),
            "total_time_ms": round(total_ms, 1),
            "node_count": len(graph.nodes),
            "edge_count": len(graph.edges),
            "detection_count": len(detections),
            "detection_mode": self._detector.mode,
        }

        return PipelineResult(
            tikz_code=tikz_code,
            styles_code=styles_code,
            standalone_code=standalone_code,
            graph=graph,
            detections=detections,
            metrics={**metrics, "preview_base64": preview_b64},  # type: ignore[arg-type]
        )


def load_image_from_bytes(data: bytes) -> np.ndarray:
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Image invalide ou format non supporté")
    return img
