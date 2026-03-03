from __future__ import annotations

from typing import Dict, Optional, Tuple


def compute_matching_score(
    profile_score: int,
    base_match_score: Optional[float],
    profile_weight: float,
) -> Tuple[int, Dict[str, int]]:
    profile_score = max(0, min(100, int(profile_score)))
    safe_weight = max(0.0, min(1.0, float(profile_weight)))

    if base_match_score is None:
        matching_score = profile_score
        breakdown = {
            "base_match": 0,
            "profile_impact": profile_score,
            "weight_profile_pct": int(round(safe_weight * 100)),
        }
        return matching_score, breakdown

    base = max(0.0, min(100.0, float(base_match_score)))
    weighted_profile = safe_weight * profile_score
    weighted_base = (1.0 - safe_weight) * base
    combined = int(round(weighted_base + weighted_profile))
    matching_score = max(0, min(100, combined))

    breakdown = {
        "base_match": int(round(base)),
        "profile_impact": int(round(weighted_profile)),
        "weight_profile_pct": int(round(safe_weight * 100)),
    }
    return matching_score, breakdown
