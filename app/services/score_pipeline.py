from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.core.config import settings
from app.services.scoring import compute_profile_score
from app.services.matching import compute_matching_score
from app.services.scoring_insights import build_scoring_insights


def build_score_response(payload: Dict[str, Any]) -> Dict[str, Any]:
    score, breakdown, notes, talent_id = compute_profile_score(
        payload,
        inactivity_days_limit=settings.INACTIVITY_DAYS_LIMIT,
    )
    score = max(0, min(100, int(score)))

    base_match_score: Optional[float] = payload.get("base_match_score")
    if base_match_score is None and isinstance(payload.get("request"), dict):
        base_match_score = payload["request"].get("base_match_score")

    matching_score, matching_breakdown = compute_matching_score(
        profile_score=score,
        base_match_score=base_match_score,
        profile_weight=settings.MATCHING_PROFILE_WEIGHT,
    )

    insights = build_scoring_insights(
        score=score,
        breakdown=breakdown,
        notes=notes,
        threshold=settings.SCORE_THRESHOLD,
    )

    matching_delta = None
    if base_match_score is not None:
        safe_base = max(0.0, min(100.0, float(base_match_score)))
        matching_delta = int(round(matching_score - safe_base))

    return {
        "ok": True,
        "type": "PROFILE_SCORE_RESULT",
        "scoring_version": "v1.1.0",
        "talent_id": talent_id,
        "score": score,
        "score_band": insights["score_band"],
        "threshold": settings.SCORE_THRESHOLD,
        "threshold_passed": insights["threshold_passed"],
        "breakdown": breakdown,
        "notes": notes,
        "recommendations": insights["recommendations"],
        "strengths": insights["strengths"],
        "weaknesses": insights["weaknesses"],
        "matching_score": matching_score,
        "matching_delta": matching_delta,
        "matching_breakdown": matching_breakdown,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }
