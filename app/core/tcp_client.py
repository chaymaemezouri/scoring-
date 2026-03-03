import asyncio
import json
from datetime import datetime, timezone
from typing import Any, Dict

from app.core.config import settings
from app.services.json_archive import save_exchange
from app.services.monitoring import ScoreComputeTimer, metrics_store
from app.services.score_pipeline import build_score_response

async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    """
    Reads JSON lines. For each JSON payload received:
      - compute score
      - write response JSON line back
    """
    peer = writer.get_extra_info("peername")
    try:
        while True:
            try:
                line = await asyncio.wait_for(reader.readline(), timeout=settings.TCP_READ_TIMEOUT_SEC)
            except asyncio.TimeoutError:
                # no data; keep connection alive or close (MVP: close)
                break

            if not line:
                break

            raw = line.decode("utf-8", errors="replace").strip()
            if not raw:
                continue

            # Parse JSON
            try:
                payload: Dict[str, Any] = json.loads(raw)
            except json.JSONDecodeError:
                metrics_store.inc_error()
                err = {"ok": False, "error": "INVALID_JSON", "message": "JSON invalide", "received_at": datetime.now(timezone.utc).isoformat()}
                writer.write((json.dumps(err, ensure_ascii=False) + "\n").encode("utf-8"))
                await writer.drain()
                continue

            # Compute score
            metrics_store.inc_request()
            with ScoreComputeTimer():
                resp = build_score_response(payload)

            try:
                save_exchange(payload=payload, response=resp, source="tcp", talent_id=resp.get("talent_id"))
            except Exception as archive_error:
                print(f"[ARCHIVE] Save failed (tcp): {archive_error}")

            writer.write((json.dumps(resp, ensure_ascii=False) + "\n").encode("utf-8"))
            await writer.drain()

    except Exception as e:
        metrics_store.inc_error()
        print(f"[TCP] Error with {peer}: {e}")
    finally:
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass

async def start_tcp_server():
    server = await asyncio.start_server(handle_client, settings.TCP_LISTEN_HOST, settings.TCP_LISTEN_PORT)
    addrs = ", ".join(str(sock.getsockname()) for sock in server.sockets or [])
    print(f"[TCP] Listening on {addrs}")
    return server