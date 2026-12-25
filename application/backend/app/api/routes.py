import asyncio
from typing import Any

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from app.api.schemas import (
    GraphEdgeSchema,
    GraphNodeSchema,
    GraphSchema,
    PreviewResponse,
    ProcessResponse,
    ResultResponse,
    StatusResponse,
    UploadResponse,
)
from app.services.detection import get_detection_service
from app.services.pipeline import ProcessingPipeline, load_image_from_bytes
from app.services.session_store import Session, SessionStatus, store

router = APIRouter(prefix="/api/v1")
_pipeline = ProcessingPipeline()


def _graph_to_schema(graph) -> GraphSchema:
    return GraphSchema(
        nodes=[GraphNodeSchema(id=n.id, type=n.type, x=n.x, y=n.y, label=n.label) for n in graph.nodes],
        edges=[GraphEdgeSchema(source=e.source, target=e.target) for e in graph.edges],
    )


def _result_payload(session: Session) -> dict[str, Any]:
    assert session.result is not None
    return session.result


@router.get("/health")
def health() -> dict[str, str]:
    detector = get_detection_service()
    return {"status": "ok", "detection_mode": detector.mode}


@router.post("/upload", response_model=UploadResponse)
async def upload(file: UploadFile = File(...)) -> UploadResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "Fichier image requis (PNG, JPEG, BMP)")
    data = await file.read()
    if len(data) < 100:
        raise HTTPException(400, "Fichier trop petit")
    suffix = ".png" if "png" in (file.content_type or "") else ".jpg"
    session = store.create(data, suffix=suffix)
    return UploadResponse(session_id=session.id)


@router.post("/upload/base64", response_model=UploadResponse)
async def upload_base64(payload: dict[str, str]) -> UploadResponse:
    import base64

    raw = payload.get("image_base64", "")
    if "," in raw:
        raw = raw.split(",", 1)[1]
    try:
        data = base64.b64decode(raw)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, f"Base64 invalide: {exc}") from exc
    session = store.create(data)
    return UploadResponse(session_id=session.id)


def _run_pipeline(session_id: str) -> None:
    session = store.get(session_id)
    if not session:
        return
    try:
        session.status = SessionStatus.RUNNING
        session.progress = 10
        session.message = "Prétraitement"
        store.update(session)

        image = load_image_from_bytes(session.image_path.read_bytes())

        session.progress = 40
        session.message = "Détection"
        store.update(session)

        result = _pipeline.run(image)

        session.progress = 100
        session.status = SessionStatus.COMPLETED
        session.message = "Terminé"
        session.result = {
            "tikz_code": result.tikz_code,
            "styles_code": result.styles_code,
            "standalone_code": result.standalone_code,
            "graph": _graph_to_schema(result.graph).model_dump(),
            "metrics": {k: v for k, v in result.metrics.items() if k != "preview_base64"},
            "preview_base64": result.metrics.get("preview_base64", ""),
        }
        store.update(session)
    except Exception as exc:  # noqa: BLE001
        session.status = SessionStatus.ERROR
        session.error = str(exc)
        session.message = "Erreur"
        store.update(session)


@router.post("/process/{session_id}", response_model=ProcessResponse)
async def process(session_id: str, background_tasks: BackgroundTasks) -> ProcessResponse:
    session = store.get(session_id)
    if not session:
        raise HTTPException(404, "Session introuvable")
    if session.status == SessionStatus.RUNNING:
        raise HTTPException(409, "Traitement déjà en cours")

    session.status = SessionStatus.PENDING
    session.progress = 0
    store.update(session)
    background_tasks.add_task(_run_pipeline, session_id)
    return ProcessResponse(session_id=session_id)


@router.post("/process-sync/{session_id}", response_model=ResultResponse)
async def process_sync(session_id: str) -> ResultResponse:
    """Traitement immédiat (utile pour debug sans polling)."""
    await asyncio.to_thread(_run_pipeline, session_id)
    session = store.get(session_id)
    if not session or session.status != SessionStatus.COMPLETED:
        raise HTTPException(500, session.error if session else "Échec")
    data = _result_payload(session)
    return ResultResponse(
        session_id=session_id,
        status=session.status.value,
        tikz_code=data["tikz_code"],
        styles_code=data.get("styles_code", ""),
        standalone_code=data.get("standalone_code", ""),
        graph=GraphSchema(**data["graph"]),
        metrics=data.get("metrics", {}),
    )


@router.get("/status/{session_id}", response_model=StatusResponse)
def status(session_id: str) -> StatusResponse:
    session = store.get(session_id)
    if not session:
        raise HTTPException(404, "Session introuvable")
    return StatusResponse(
        session_id=session_id,
        status=session.status.value,
        progress=session.progress,
        message=session.message or (session.error or ""),
    )


@router.get("/result/{session_id}", response_model=ResultResponse)
def result(session_id: str) -> ResultResponse:
    session = store.get(session_id)
    if not session:
        raise HTTPException(404, "Session introuvable")
    if session.status != SessionStatus.COMPLETED or not session.result:
        raise HTTPException(409, f"Pas encore prêt (statut: {session.status.value})")
    data = _result_payload(session)
    return ResultResponse(
        session_id=session_id,
        status=session.status.value,
        tikz_code=data["tikz_code"],
        styles_code=data.get("styles_code", ""),
        standalone_code=data.get("standalone_code", ""),
        graph=GraphSchema(**data["graph"]),
        metrics=data.get("metrics", {}),
    )


@router.get("/preview/{session_id}", response_model=PreviewResponse)
def preview(session_id: str) -> PreviewResponse:
    session = store.get(session_id)
    if not session or not session.result:
        raise HTTPException(404, "Aperçu indisponible")
    b64 = session.result.get("preview_base64", "")
    if not b64:
        raise HTTPException(404, "Aperçu non généré")
    return PreviewResponse(session_id=session_id, image_base64=b64)
