from typing import Any, Literal

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    session_id: str
    message: str = "Image enregistrée"


class ProcessResponse(BaseModel):
    session_id: str
    status: Literal["accepted"] = "accepted"


class StatusResponse(BaseModel):
    session_id: str
    status: str
    progress: int
    message: str = ""


class GraphNodeSchema(BaseModel):
    id: str
    type: str
    x: float
    y: float
    label: str = ""


class GraphEdgeSchema(BaseModel):
    source: str
    target: str


class GraphSchema(BaseModel):
    nodes: list[GraphNodeSchema]
    edges: list[GraphEdgeSchema]


class ResultResponse(BaseModel):
    session_id: str
    status: str
    tikz_code: str
    styles_code: str = ""
    standalone_code: str = ""
    graph: GraphSchema
    metrics: dict[str, Any] = Field(default_factory=dict)


class PreviewResponse(BaseModel):
    session_id: str
    image_base64: str
