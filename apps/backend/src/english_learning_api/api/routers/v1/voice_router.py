from __future__ import annotations

import asyncio
import base64
import json
import threading
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

from english_learning_api.application.voice_application import (
    VOICE_MODELS,
    build_session_ready,
)
from english_learning_api.shared.utils import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="", tags=["voice"])

SESSION_CLOSED_CODE = 4408
SESSION_CLOSED_REASON = "SESSION_CLOSED"
# Single fixed model (product decision 2026-11-07): contract owns the allowlist,
# re-exported via the application layer. LFM / runtime switching removed.


def _active_session(request: Request) -> str | None:
    return getattr(request.app.state, "active_session_id", None)


def _guard(request: Request) -> threading.Lock:
    lock = getattr(request.app.state, "session_guard", None)
    if lock is None:
        lock = threading.Lock()
        request.app.state.session_guard = lock
    return lock


@router.post("/voice/sessions")
def start_session(request: Request, body: dict[str, Any] | None = None) -> dict[str, Any]:
    data = body or {}
    user_id = (
        data.get("user_id")
        or data.get("userId")
        or data.get("user")
        or "default"
    )
    topic_id = (
        data.get("topic_id")
        or data.get("topicId")
        or data.get("topic")
        or "travel"
    )

    lock = _guard(request)
    with lock:
        if _active_session(request) is not None:
            raise HTTPException(status_code=409, detail="a voice session is already active")
        try:
            briefing, session_id = request.app.state.application_voice.start_session(
                str(user_id), str(topic_id)
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - infra
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        request.app.state.active_session_id = session_id
        request.app.state.voice_turn_lock = asyncio.Lock()

    briefing_dict = {
        "topic": briefing.topic,
        "target_phrases": list(briefing.target_phrases),
        "habit_focus": briefing.habit_focus,
    }
    return {
        "session_id": session_id,
        "briefing": briefing_dict,
        "topic": briefing.topic,
        "target_phrases": list(briefing.target_phrases),
        "habit_focus": briefing.habit_focus,
    }


@router.post("/voice/sessions/{session_id}/audio")
async def upload_audio(request: Request, session_id: str) -> dict[str, Any]:
    turn_index = 0
    qp = request.query_params
    if "turn_index" in qp:
        try:
            turn_index = int(qp.get("turn_index", "0"))
        except (TypeError, ValueError):
            turn_index = 0
    elif "turn" in qp:
        try:
            turn_index = int(qp.get("turn", "0"))
        except (TypeError, ValueError):
            turn_index = 0

    try:
        uuid.UUID(str(session_id))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(status_code=400, detail="invalid session_id")

    data = b""
    content_type = request.headers.get("content-type", "")
    if "multipart" in content_type:
        form = await request.form()
        if "turn_index" in form:
            try:
                turn_index = int(form.get("turn_index"))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                pass
        elif "turn" in form:
            try:
                turn_index = int(form.get("turn"))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                pass
        for value in form.values():
            if hasattr(value, "read"):
                data = await value.read()  # type: ignore[union-attr]
                break
        if not data and "audio" in form:
            val = form.get("audio")
            if hasattr(val, "read"):
                data = await val.read()  # type: ignore[union-attr]
    else:
        data = await request.body()

    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="audio payload too large")

    store = getattr(request.app.state, "audio_store", None)
    if store is not None:
        try:
            store.save(session_id, turn_index, data)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "session_id": session_id,
        "turn_index": turn_index,
        "bytes": len(data),
    }


@router.get("/voice/sessions/{session_id}/audio/{turn_index}")
def get_audio(request: Request, session_id: str, turn_index: int) -> FileResponse:
    try:
        uuid.UUID(str(session_id))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(status_code=400, detail="invalid session_id")
    store = getattr(request.app.state, "audio_store", None)
    if store is None:
        raise HTTPException(status_code=404, detail="audio store unavailable")
    path = store.path_for(session_id, turn_index)
    if not path.exists():
        raise HTTPException(status_code=404, detail="audio not found")
    return FileResponse(path, media_type="audio/webm")


@router.post("/voice/sessions/{session_id}/end")
def end_session(request: Request, session_id: str) -> dict[str, Any]:
    try:
        request.app.state.application_voice.end_session(session_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        lock = _guard(request)
        with lock:
            if _active_session(request) == session_id:
                request.app.state.active_session_id = None
    return {"session_id": session_id, "ended": True}


@router.websocket("/voice/sessions/{session_id}")
async def voice_turns(websocket: WebSocket, session_id: str) -> None:
    app = websocket.app
    av = app.state.application_voice
    # Join-guard (S1-T1): only the active session may attach. Anything else
    # is denied before accept so no stray connection ever opens.
    if getattr(app.state, "active_session_id", None) != session_id:
        await websocket.close(code=SESSION_CLOSED_CODE, reason=SESSION_CLOSED_REASON)
        return
    await websocket.accept()
    # LLD §7.2.2: session_ready is always the first frame after accept.
    await websocket.send_json(build_session_ready(session_id))
    while True:
        try:
            message = await websocket.receive()
        except WebSocketDisconnect:
            break
        except RuntimeError:
            break
        if message.get("type") == "websocket.disconnect":
            break
        text = message.get("text")
        data: Any = {}
        if text is not None:
            try:
                data = json.loads(text)
                if not isinstance(data, dict):
                    data = {"text": str(data)}
            except (json.JSONDecodeError, ValueError):
                data = {"text": text}
        elif message.get("bytes") is not None:
            data = {"text": ""}
        # session_end frees the single-session slot like REST end;
        # it is never treated as a user turn.
        if isinstance(data, dict) and data.get("type") == "session_end":
            try:
                await asyncio.to_thread(av.end_session, session_id)
            except Exception:  # noqa: BLE001 - end must free the slot anyway
                logger.exception("WS session_end: end_session failed for %s", session_id)
            finally:
                if getattr(app.state, "active_session_id", None) == session_id:
                    app.state.active_session_id = None
            await websocket.close(code=1000)
            break
        user_text = ""
        if isinstance(data, dict):
            user_text = (
                data.get("text")
                or data.get("transcript")
                or data.get("user_text")
                or data.get("userText")
                or ""
            )
        model = data.get("model")
        if model is not None and (not isinstance(model, str) or model not in VOICE_MODELS):
            await websocket.send_json({"error": "Unsupported voice model"})
            continue
        try:
            async with app.state.voice_turn_lock:
                speech = "audio" in data
                if speech:
                    if av.speech is None:
                        raise RuntimeError("Zipformer/Pocket speech service is not configured")
                    encoded = data["audio"]
                    if not isinstance(encoded, str) or len(encoded) > 7_000_000:
                        raise ValueError("Invalid or oversized audio")
                    user_text = await asyncio.to_thread(av.speech.transcribe, base64.b64decode(encoded, validate=True))
                    if not user_text.strip():
                        raise ValueError("No speech recognized; please try again")
                reply_text, follow_up = await asyncio.to_thread(
                    av.handle_turn, session_id, str(user_text), model, speech
                )
                audio = await asyncio.to_thread(av.get_last_audio, session_id)
        except Exception as exc:  # noqa: BLE001
            await websocket.send_json({"error": str(exc)})
            continue
        payload = {
            "reply": reply_text,
            "reply_text": reply_text,
            "follow_up": follow_up,
        }
        if model is not None:
            payload["model"] = model
        if audio:
            payload["audio"] = base64.b64encode(audio).decode("ascii")
            payload["audio_mime"] = "audio/wav" if speech else "audio/mpeg"
        if speech:
            payload["transcript"] = user_text
        await websocket.send_json(payload)
