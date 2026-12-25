from pathlib import Path

import cv2
import numpy as np


def make_star_topology(width: int = 960, height: int = 540) -> np.ndarray:
    """Figure de démo : routeur — switch — 2 PC (fond blanc, icônes colorées)."""
    img = np.full((height, width, 3), 255, dtype=np.uint8)

    router = (170, 230, 130, 110)
    switch = (420, 250, 190, 80)
    pc1 = (730, 120, 100, 110)
    pc2 = (730, 330, 100, 110)

    def rect(box, color, label):
        x, y, w, h = box
        cv2.rectangle(img, (x, y), (x + w, y + h), color, -1)
        cv2.rectangle(img, (x, y), (x + w, y + h), (40, 40, 40), 2)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        cv2.putText(
            img,
            label,
            (x + (w - tw) // 2, y + (h + th) // 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

    def center(box):
        x, y, w, h = box
        return (x + w // 2, y + h // 2)

    cv2.line(img, center(router), center(switch), (90, 90, 90), 4)
    cv2.line(img, center(switch), center(pc1), (90, 90, 90), 4)
    cv2.line(img, center(switch), center(pc2), (90, 90, 90), 4)

    rect(router, (210, 90, 40), "R1")
    rect(switch, (50, 160, 40), "SW")
    rect(pc1, (40, 90, 200), "PC1")
    rect(pc2, (40, 90, 200), "PC2")
    return img


def save_sample(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), make_star_topology())
    return path


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[2] / "samples" / "star_topology.png"
    save_sample(out)
    print(out)
