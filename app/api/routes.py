from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter, Body, Depends

from app.api.dependencies import require_api_key
from app.services.json_archive import save_exchange
from app.services.monitoring import ScoreComputeTimer, metrics_store
from app.services.score_pipeline import build_score_response
from app.models.schemas import ProfileUpdatedEvent, ProfileUpdatedEventResult, ScoreRequestPayload, ScoreResult

router = APIRouter(prefix="/ai", tags=["AI Scoring"])

@router.post("/profile/score")
async def score_profile_http(
    payload: ScoreRequestPayload = Body(...),
    _: None = Depends(require_api_key),
) -> ScoreResult:
    metrics_store.inc_request()
    payload_dict = payload.model_dump(mode="json", exclude_none=True)
    with ScoreComputeTimer():
        response = build_score_response(payload_dict)

    try:
        save_exchange(payload=payload_dict, response=response, source="http", talent_id=response.get("talent_id"))
    except Exception as archive_error:
        print(f"[ARCHIVE] Save failed (http): {archive_error}")

    return response


@router.post("/events/profile-updated")
async def profile_updated_event(
    event: ProfileUpdatedEvent,
    _: None = Depends(require_api_key),
) -> ProfileUpdatedEventResult:
    metrics_store.inc_request()
    payload = event.payload.model_dump(mode="json", exclude_none=True)

    with ScoreComputeTimer():
        response = build_score_response(payload)

    try:
        save_exchange(payload={"event": event.model_dump(mode="json"), "request": payload}, response=response, source="webhook", talent_id=response.get("talent_id"))
    except Exception as archive_error:
        print(f"[ARCHIVE] Save failed (webhook): {archive_error}")

    return {
        "ok": True,
        "event_type": event.event_type,
        "event_id": event.event_id,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "result": response,
    }


@router.get("/metrics")
async def get_metrics(_: None = Depends(require_api_key)) -> Dict[str, Any]:
    return {
        "ok": True,
        "type": "SERVICE_METRICS",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics_store.snapshot(),
    }

