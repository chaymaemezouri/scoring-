from __future__ import annotations

import asyncio
import json

from app.core.tcp_client import handle_client


def _sample_payload() -> dict:
    return {
        "id": "tal-tcp-1",
        "verified": True,
        "last_login_at": "2026-03-02T10:30:00Z",
        "base_match_score": 65,
        "talent_profile": {
            "first_name": "Bob",
            "last_name": "Test",
            "bio": "Engineer backend Python avec experience cloud et architecture microservices.",
            "tjM": 500,
            "skills": [{"skill_name": "Python", "level": "EXPERT", "years_experience": 5}],
            "experiences": [{"company": "X", "position": "Dev", "is_current": True, "start_date": "2024-01-01"}],
            "education": [{"degree": "Master", "institution": "ENSA"}],
            "certifications": [{"name": "AWS"}],
            "portfolio_links": [{"url": "https://github.com/bob", "platform": "github"}],
            "documents": [{"document_type": "CV"}],
            "availability_slots": [{"available": True}],
            "status": "ACTIVE",
            "availability": "AVAILABLE",
        },
    }


def test_tcp_score_integration_smoke():
    async def _run() -> dict:
        server = await asyncio.start_server(handle_client, "127.0.0.1", 0)
        host, port = server.sockets[0].getsockname()[:2]

        reader, writer = await asyncio.open_connection(host, port)
        writer.write((json.dumps(_sample_payload(), ensure_ascii=False) + "\n").encode("utf-8"))
        await writer.drain()

        line = await asyncio.wait_for(reader.readline(), timeout=5)
        response = json.loads(line.decode("utf-8"))

        writer.close()
        await writer.wait_closed()

        server.close()
        await server.wait_closed()

        return response

    response = asyncio.run(_run())

    assert response["ok"] is True
    assert response["type"] == "PROFILE_SCORE_RESULT"
    assert 0 <= response["score"] <= 100
    assert 0 <= response["matching_score"] <= 100
    assert "matching_breakdown" in response
