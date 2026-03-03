from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def _sample_payload() -> dict:
    return {
        "id": "tal-123",
        "verified": True,
        "last_login_at": "2026-03-02T10:30:00Z",
        "base_match_score": 70,
        "talent_profile": {
            "first_name": "Alice",
            "last_name": "Martin",
            "bio": "Developpeuse backend Python avec solide experience API cloud.",
            "tjM": 600,
            "skills": [
                {"skill_name": "Python", "level": "EXPERT", "years_experience": 6},
                {"skill_name": "FastAPI", "level": "ADVANCED", "years_experience": 3},
            ],
            "experiences": [
                {"company": "TechCo", "position": "Backend Engineer", "is_current": True, "start_date": "2024-01-01"}
            ],
            "education": [{"degree": "Master", "institution": "ENSA"}],
            "certifications": [{"name": "AWS"}],
            "portfolio_links": [
                {"url": "https://github.com/alice", "platform": "github"},
                {"url": "https://linkedin.com/in/alice", "platform": "linkedin"},
            ],
            "documents": [{"document_type": "CV"}],
            "availability_slots": [{"available": True}],
            "status": "ACTIVE",
            "availability": "AVAILABLE",
        },
    }


def test_profile_score_http_success():
    app.state.tcp_server = None
    app.state.tcp_task = None
    client = TestClient(app)

    response = client.post("/ai/profile/score", json=_sample_payload())
    assert response.status_code == 200

    data = response.json()
    assert data["ok"] is True
    assert 0 <= data["score"] <= 100
    assert 0 <= data["matching_score"] <= 100
    assert data["scoring_version"] == "v1.1.0"
    assert data["score_band"] in {"LOW", "MEDIUM", "HIGH", "ELITE"}
    assert isinstance(data["threshold_passed"], bool)
    assert "breakdown" in data
    assert "recommendations" in data
    assert "strengths" in data
    assert "weaknesses" in data
    assert isinstance(data["matching_delta"], int)
    assert "matching_breakdown" in data


def test_profile_updated_event_recompute_success():
    app.state.tcp_server = None
    app.state.tcp_task = None
    client = TestClient(app)

    event_payload = {
        "event_type": "PROFILE_UPDATED",
        "event_id": "evt-1",
        "payload": _sample_payload(),
    }
    response = client.post("/ai/events/profile-updated", json=event_payload)
    assert response.status_code == 200

    data = response.json()
    assert data["ok"] is True
    assert data["event_type"] == "PROFILE_UPDATED"
    assert data["result"]["type"] == "PROFILE_SCORE_RESULT"


def test_profile_score_validation_error():
    app.state.tcp_server = None
    app.state.tcp_task = None
    client = TestClient(app)

    invalid_payload = {"foo": "bar"}
    response = client.post("/ai/profile/score", json=invalid_payload)
    assert response.status_code == 422

    data = response.json()
    assert data["ok"] is False
    assert data["error"] == "VALIDATION_ERROR"
