from __future__ import annotations
from typing import Any, Dict, List, Tuple, Optional
from datetime import datetime, timezone

LEVEL_POINTS = {
    "BEGINNER": 1,
    "INTERMEDIATE": 2,
    "ADVANCED": 3,
    "EXPERT": 4,
}

def _has_text(x: Any) -> bool:
    return isinstance(x, str) and len(x.strip()) > 0

def _safe_list(x: Any) -> list:
    return x if isinstance(x, list) else []

def _parse_iso(dt_str: Any) -> Optional[datetime]:
    if not _has_text(dt_str):
        return None
    try:
        s = dt_str.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return datetime.fromisoformat(s)
    except Exception:
        return None

def _unwrap_payload(payload: Dict[str, Any]) -> Tuple[Dict[str, Any], Optional[str], List[str]]:
    """
    Supports:
      - Direct payload: {id, verified, last_login_at, talent_profile: {...}}
      - Wrapped payload: {saved_at, source, talent_id, request: {...}}
    Returns: (request_obj, talent_id, notes)
    """
    notes: List[str] = []
    talent_id = payload.get("talent_id")

    # if wrapper
    if isinstance(payload.get("request"), dict):
        req = payload["request"]
        # if wrapper talent_id missing, fallback to request.id
        if talent_id is None:
            talent_id = req.get("id")
        return req, (str(talent_id) if talent_id else None), notes

    # direct
    if talent_id is None:
        talent_id = payload.get("id")
    return payload, (str(talent_id) if talent_id else None), notes

def compute_profile_score(payload: Dict[str, Any], inactivity_days_limit: int = 30) -> Tuple[int, Dict[str, int], List[str], Optional[str]]:
    """
    Returns: score(0-100), breakdown, notes, talent_id
    """
    breakdown: Dict[str, int] = {}
    notes: List[str] = []

    req, talent_id, unwrap_notes = _unwrap_payload(payload)
    notes.extend(unwrap_notes)

    verified = req.get("verified") is True
    last_login_at = _parse_iso(req.get("last_login_at"))

    tp = req.get("talent_profile") if isinstance(req.get("talent_profile"), dict) else {}
    if not tp:
        return 0, {"payload": 0}, ["talent_profile manquant dans le JSON (attendu dans request.talent_profile)."], talent_id

    # ---- A) Base identity & quality (20) ----
    a = 0
    if _has_text(tp.get("first_name")) and _has_text(tp.get("last_name")):
        a += 5
    else:
        notes.append("Ajouter prénom + nom.")
    if _has_text(tp.get("bio")) and len(tp["bio"].strip()) >= 40:
        a += 7
    else:
        notes.append("Ajouter une bio (>= 40 caractères).")
    if isinstance(tp.get("tjM"), (int, float)) and tp["tjM"] > 0:
        a += 3
    else:
        notes.append("Renseigner le TJM (ou salaire).")
    if verified:
        a += 5
    else:
        notes.append("Compte non vérifié (bonus manquant).")
    breakdown["base"] = min(a, 20)

    # ---- B) Skills (30) ----
    skills = _safe_list(tp.get("skills"))
    b = 0
    valid_skills = 0
    level_sum = 0
    years_sum = 0.0

    for s in skills:
        if not isinstance(s, dict):
            continue
        if not _has_text(s.get("skill_name")):
            continue
        valid_skills += 1
        level = (s.get("level") or "").upper().strip()
        level_sum += LEVEL_POINTS.get(level, 0)
        y = s.get("years_experience")
        if isinstance(y, (int, float)) and y >= 0:
            years_sum += float(y)

    b += min(valid_skills, 12) * 1.5  # 0..18
    if valid_skills > 0:
        avg_level = level_sum / valid_skills  # 0..4
        b += (avg_level / 4.0) * 8.0          # 0..8
    else:
        notes.append("Ajouter des compétences (skills).")

    b += min(years_sum, 6.0) / 6.0 * 4.0      # 0..4
    breakdown["skills"] = int(round(min(b, 30)))

    # ---- C) Experiences (15) ----
    exps = _safe_list(tp.get("experiences"))
    c = 0
    valid_exp = 0
    has_current = False
    for e in exps:
        if not isinstance(e, dict):
            continue
        if _has_text(e.get("company")) and _has_text(e.get("position")):
            valid_exp += 1
            if e.get("is_current") is True or (e.get("end_date") is None and _has_text(e.get("start_date"))):
                has_current = True

    if valid_exp >= 1:
        c += 10
        if has_current:
            c += 5
    else:
        notes.append("Ajouter au moins 1 expérience.")
    breakdown["experiences"] = min(c, 15)

    # ---- D) Education (8) ----
    edu = _safe_list(tp.get("education"))
    d = 0
    if len(edu) >= 1:
        d += 6
        e0 = edu[0] if isinstance(edu[0], dict) else {}
        if _has_text(e0.get("degree")) and _has_text(e0.get("institution")):
            d += 2
    else:
        notes.append("Ajouter au moins 1 formation (education).")
    breakdown["education"] = min(d, 8)

    # ---- E) Certifications (5) ----
    certs = _safe_list(tp.get("certifications"))
    breakdown["certifications"] = 5 if len(certs) >= 1 else 0
    if len(certs) == 0:
        notes.append("Ajouter des certifications (optionnel).")

    # ---- F) Portfolio links (7) ----
    links = _safe_list(tp.get("portfolio_links"))
    f = 0
    valid_links = 0
    platforms = set()
    for l in links:
        if isinstance(l, dict) and _has_text(l.get("url")):
            valid_links += 1
            p = l.get("platform")
            if _has_text(p):
                platforms.add(p.upper().strip())
    if valid_links >= 1:
        f += 5
        if len(platforms) >= 2:
            f += 2
    else:
        notes.append("Ajouter au moins 1 lien portfolio (GitHub/LinkedIn...).")
    breakdown["portfolio"] = min(f, 7)

    # ---- G) Documents (CV) (8) ----
    docs = _safe_list(tp.get("documents"))
    has_cv = any(isinstance(d0, dict) and (str(d0.get("document_type") or "").upper() == "CV") for d0 in docs)
    breakdown["documents"] = 8 if has_cv else 0
    if not has_cv:
        notes.append("Uploader un CV (document_type=CV).")

    # ---- H) Availability slots (5) ----
    slots = _safe_list(tp.get("availability_slots"))
    available_slots = sum(1 for s in slots if isinstance(s, dict) and s.get("available") is True)
    breakdown["availability_slots"] = 5 if available_slots >= 1 else 0
    if available_slots == 0:
        notes.append("Renseigner au moins 1 availability_slot disponible.")

    # ---- I) Penalty (0..-10) ----
    penalty = 0
    status = (tp.get("status") or "").upper().strip()
    availability = (tp.get("availability") or "").upper().strip()
    if status != "ACTIVE":
        penalty += 5
        notes.append("Profil pas ACTIVE (pénalité).")
    if availability not in ["AVAILABLE", "OPEN", "ACTIVE"]:
        penalty += 3
        notes.append("Disponibilité pas AVAILABLE (pénalité).")

    if last_login_at:
        now = datetime.now(timezone.utc)
        delta_days = (now - last_login_at).days
        if delta_days > inactivity_days_limit:
            penalty += 2
            notes.append(f"Inactivité > {inactivity_days_limit} jours (pénalité légère).")

    breakdown["penalty"] = -min(penalty, 10)

    total = sum(v for v in breakdown.values() if isinstance(v, int))
    total = max(0, min(100, total))
    return total, breakdown, notes, talent_id