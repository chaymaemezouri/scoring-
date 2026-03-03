from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from typing import Any, Dict, Optional

from app.core.config import settings


def save_exchange(payload: Dict[str, Any], response: Dict[str, Any], source: str, talent_id: Optional[str] = None) -> tuple[Path, Path]:
    archive_dir = Path(settings.JSON_ARCHIVE_DIR)
    archive_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    safe_source = (source or "unknown").strip().lower()
    safe_talent = (talent_id or "unknown").replace(" ", "_")
    exchange_id = uuid4().hex[:8]
    base_name = f"{timestamp}_{safe_source}_{safe_talent}_{exchange_id}"

    request_path = archive_dir / f"request_{base_name}.json"
    response_path = archive_dir / f"response_{base_name}.json"

    request_content = {
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "source": safe_source,
        "talent_id": talent_id,
        "exchange_id": exchange_id,
        "request": payload,
    }

    response_content = {
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "source": safe_source,
        "talent_id": talent_id,
        "exchange_id": exchange_id,
        "response": response,
    }

    request_path.write_text(json.dumps(request_content, ensure_ascii=False, indent=2), encoding="utf-8")
    response_path.write_text(json.dumps(response_content, ensure_ascii=False, indent=2), encoding="utf-8")

    return request_path, response_path