from dataclasses import dataclass, field
from typing import Literal

NodeType = Literal["router", "switch", "pc", "server"]


@dataclass
class BoundingBox:
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def cx(self) -> float:
        return (self.x1 + self.x2) / 2

    @property
    def cy(self) -> float:
        return (self.y1 + self.y2) / 2

    @property
    def w(self) -> float:
        return self.x2 - self.x1

    @property
    def h(self) -> float:
        return self.y2 - self.y1


@dataclass
class Detection:
    class_name: str
    confidence: float
    bbox: BoundingBox


@dataclass
class NetworkNode:
    id: str
    type: NodeType
    x: float
    y: float
    label: str = ""


@dataclass
class NetworkEdge:
    source: str
    target: str
    orthogonal: bool = False


@dataclass
class TopologyGraph:
    nodes: list[NetworkNode] = field(default_factory=list)
    edges: list[NetworkEdge] = field(default_factory=list)


@dataclass
class PipelineResult:
    tikz_code: str
    styles_code: str
    standalone_code: str
    graph: TopologyGraph
    detections: list[Detection]
    metrics: dict[str, float | int | str]
