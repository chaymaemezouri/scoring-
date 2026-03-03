from __future__ import annotations

from typing import Dict, List


def _score_band(score: int) -> str:
    if score < 40:
        return "LOW"
    if score < 60:
        return "MEDIUM"
    if score < 80:
        return "HIGH"
    return "ELITE"


def _unique_notes(notes: List[str], max_items: int = 5) -> List[str]:
    seen = set()
    result: List[str] = []
    for note in notes:
        normalized = note.strip().lower()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(note.strip())
        if len(result) >= max_items:
            break
    return result


def _human_label(key: str) -> str:
    labels = {
        "base": "Identité & Qualité",
        "skills": "Compétences",
        "experiences": "Expériences",
        "education": "Formation",
        "certifications": "Certifications",
        "portfolio": "Portfolio",
        "documents": "Documents",
        "availability_slots": "Disponibilité",
        "penalty": "Pénalités",
    }
    return labels.get(key, key)


def build_scoring_insights(score: int, breakdown: Dict[str, int], notes: List[str], threshold: int) -> Dict[str, object]:
    positive_items = [(k, v) for k, v in breakdown.items() if k != "penalty" and isinstance(v, int) and v > 0]
    positive_items.sort(key=lambda item: item[1], reverse=True)

    strengths = [_human_label(key) for key, _ in positive_items[:3]]

    weak_items = [k for k, v in breakdown.items() if k != "penalty" and isinstance(v, int) and v == 0]
    if isinstance(breakdown.get("penalty"), int) and breakdown.get("penalty", 0) < 0:
        weak_items.append("penalty")
    weaknesses = [_human_label(key) for key in weak_items[:3]]

    return {
        "score_band": _score_band(score),
        "threshold_passed": score >= threshold,
        "recommendations": _unique_notes(notes, max_items=5),
        "strengths": strengths,
        "weaknesses": weaknesses,
    }
