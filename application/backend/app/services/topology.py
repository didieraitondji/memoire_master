from __future__ import annotations

import math
from collections import defaultdict

from app.config import settings
from app.models.domain import Detection, NetworkEdge, NetworkNode, TopologyGraph

_PREFIX = {"router": "r", "switch": "s", "pc": "pc", "server": "srv"}
_LABEL = {"router": "R", "switch": "SW", "pc": "PC", "server": "SRV"}
_counters: dict[str, int] = defaultdict(int)


def _next_id(class_name: str) -> tuple[str, str]:
    prefix = _PREFIX.get(class_name, "n")
    _counters[prefix] += 1
    node_id = f"{prefix}{_counters[prefix]}"
    label = f"{_LABEL.get(class_name, 'N')}{_counters[prefix]}"
    return node_id, label


def _dist(ax: float, ay: float, bx: float, by: float) -> float:
    return math.hypot(ax - bx, ay - by)


class TopologyBuilder:
    def build(self, detections: list[Detection]) -> TopologyGraph:
        _counters.clear()
        graph = TopologyGraph()
        equipment = [d for d in detections if d.class_name in _PREFIX]

        for det in equipment:
            node_id, label = _next_id(det.class_name)
            graph.nodes.append(
                NetworkNode(
                    id=node_id,
                    type=det.class_name,  # type: ignore[arg-type]
                    x=det.bbox.cx,
                    y=det.bbox.cy,
                    label=label,
                )
            )

        if len(graph.nodes) >= 2:
            graph.edges = self._hierarchical_edges(graph.nodes)

        return graph

    def _hierarchical_edges(self, nodes: list[NetworkNode]) -> list[NetworkEdge]:
        """Cœur (routeur/switch/serveur) en MST, hôtes reliés au cœur le plus proche."""
        core = [n for n in nodes if n.type in {"router", "switch", "server"}]
        access = [n for n in nodes if n.type == "pc"]
        if not core:
            return self._mst_edges(nodes)

        edges = self._mst_edges(core)
        for host in access:
            nearest = min(core, key=lambda c: _dist(host.x, host.y, c.x, c.y))
            edges.append(NetworkEdge(host.id, nearest.id))
        return edges

    def _mst_edges(self, nodes: list[NetworkNode]) -> list[NetworkEdge]:
        """Arbre couvrant minimal : une topologie réseau est souvent un graphe sparse."""
        n = len(nodes)
        xs = [nd.x for nd in nodes]
        ys = [nd.y for nd in nodes]
        span = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
        max_dist = span * 0.85
        if n >= 2:
            nearest = []
            for i, a in enumerate(nodes):
                dmin = min(_dist(a.x, a.y, b.x, b.y) for j, b in enumerate(nodes) if i != j)
                nearest.append(dmin)
            median_nn = sorted(nearest)[len(nearest) // 2]
            max_dist = max(max_dist, median_nn * settings.link_max_factor)

        pairs: list[tuple[float, int, int]] = []
        for i in range(n):
            for j in range(i + 1, n):
                d = _dist(nodes[i].x, nodes[i].y, nodes[j].x, nodes[j].y)
                if d <= max_dist:
                    pairs.append((d, i, j))
        pairs.sort()

        parent = list(range(n))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        edges: list[NetworkEdge] = []
        for _d, i, j in pairs:
            pi, pj = find(i), find(j)
            if pi == pj:
                continue
            parent[pi] = pj
            edges.append(NetworkEdge(nodes[i].id, nodes[j].id))
            if len(edges) == n - 1:
                break
        return edges


def optimize_edge_routing(graph: TopologyGraph) -> None:
    nodes = {n.id: n for n in graph.nodes}
    for edge in graph.edges:
        a, b = nodes.get(edge.source), nodes.get(edge.target)
        if not a or not b:
            continue
        dx, dy = abs(a.x - b.x), abs(a.y - b.y)
        edge.orthogonal = dx > 20 and dy > 20
