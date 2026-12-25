from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.config import TEMPLATES_DIR, settings
from app.models.domain import TopologyGraph


class TikZGenerator:
    def __init__(self) -> None:
        self._env = Environment(
            loader=FileSystemLoader(TEMPLATES_DIR),
            autoescape=select_autoescape(enabled_extensions=()),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def generate(self, graph: TopologyGraph) -> tuple[str, str, str]:
        tpl = self._env.get_template("network_topology.tex.j2")
        coords = self._normalize(graph)

        nodes = [
            {
                "id": n.id,
                "type": n.type,
                "x": coords[n.id][0],
                "y": coords[n.id][1],
                "label": n.label or n.id.upper(),
            }
            for n in graph.nodes
        ]
        edges = []
        for e in graph.edges:
            path = f"({e.source}) |- ({e.target})" if e.orthogonal else f"({e.source}) -- ({e.target})"
            edges.append({"path": path})

        tikz_body = tpl.render(nodes=nodes, edges=edges)
        styles_path = TEMPLATES_DIR / "network_styles.tikz"
        styles = styles_path.read_text(encoding="utf-8") if styles_path.is_file() else ""
        standalone = self._env.get_template("standalone.tex.j2").render(
            styles=styles.strip(),
            body=tikz_body.strip(),
        )
        return tikz_body, styles, standalone

    def _normalize(self, graph: TopologyGraph) -> dict[str, tuple[float, float]]:
        if not graph.nodes:
            return {}
        xs = [n.x for n in graph.nodes]
        ys = [n.y for n in graph.nodes]
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        spanx = max(maxx - minx, 1.0)
        spany = max(maxy - miny, 1.0)
        scale = min(settings.tikz_width / spanx, settings.tikz_height / spany)
        cx = (minx + maxx) / 2
        cy = (miny + maxy) / 2
        return {
            n.id: (round((n.x - cx) * scale, 2), round(-(n.y - cy) * scale, 2))
            for n in graph.nodes
        }
