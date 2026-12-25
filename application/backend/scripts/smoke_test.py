"""Smoke test du pipeline (détection heuristique + génération TikZ)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.make_sample import make_star_topology  # noqa: E402
from app.services.pipeline import ProcessingPipeline  # noqa: E402


def main() -> int:
    image = make_star_topology()
    result = ProcessingPipeline().run(image)
    print("mode=", result.metrics.get("detection_mode"))
    print("nodes=", result.metrics.get("node_count"), "edges=", result.metrics.get("edge_count"))
    print("--- TikZ ---")
    print(result.tikz_code)
    print("--- document ---")
    print(result.standalone_code[:400])
    if "tikzpicture" not in result.tikz_code:
        print("ERREUR: pas de environnement tikzpicture")
        return 1
    if "\\documentclass" not in result.standalone_code:
        print("ERREUR: le document autonome n'a pas de preambule")
        return 1
    if int(result.metrics["node_count"]) < 3:
        print("ERREUR: trop peu de nœuds détectés")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
