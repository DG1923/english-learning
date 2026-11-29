from __future__ import annotations

import asyncio
import base64
import hmac
import json
import os
import threading
import time
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

from english_learning_api.api.helpers.identity_deps import (
    get_current_principal,
    verify_same_origin,
)
from english_learning_api.application.voice_application import (
    VOICE_MODELS,
    build_session_ready,
)
from english_learning_api.shared.utils import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="", tags=["voice"])

SESSION_CLOSED_CODE = 4408
SESSION_CLOSED_REASON = "SESSION_CLOSED"
# A document lease is server-generated, memory-only and never written to
# sessionStorage. SessionStorage is copied when a browser tab is duplicated, so
# it cannot be the sole authority for a destructive end.
VOICE_DOC_LIVENESS_SECONDS = 5.0
AGENT_TOKEN_HEADER = "x-voice-internal-token"
AGENT_TOKEN_ENV = "VOICE_INTERNAL_TOKEN"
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


def _owner_token(data: dict[str, Any]) -> str:
    """Opaque per-tab capability. The body is never treated as an identity."""
    token = data.get("owner_token") or data.get("ownerToken") or ""
    return str(token).strip()[:256]


def _doc_lease(data: dict[str, Any]) -> str:
    """Memory-only per-document capability; never persisted in the browser."""
    token = data.get("doc_lease") or data.get("docLease") or ""
    return str(token).strip()[:256]


def _credentials(data: dict[str, Any]) -> tuple[str, str]:
    return _owner_token(data), _doc_lease(data)


def _lease_matches(request: Request, data: dict[str, Any]) -> bool:
    owner, doc = _credentials(data)
    return bool(
        owner
        and doc
        and owner == getattr(request.app.state, "active_session_owner", "")
        and doc == getattr(request.app.state, "active_session_doc_lease", "")
    )


def _touch(request: Request) -> None:
    request.app.state.active_session_last_seen = time.monotonic()


def _briefing_dict(briefing: Any) -> dict[str, Any]:
    return {
        "topic": briefing.topic,
        "target_phrases": list(briefing.target_phrases),
        "habit_focus": briefing.habit_focus,
    }


def _start_payload(
    session_id: str, briefing: dict[str, Any], owner: str, doc_lease: str
) -> dict[str, Any]:
    return {
        "session_id": session_id,
        "owner_token": owner,
        "doc_lease": doc_lease,
        "briefing": briefing,
        "topic": briefing["topic"],
        "target_phrases": briefing["target_phrases"],
        "habit_focus": briefing["habit_focus"],
    }


def _ended_registry(request: Request) -> dict[str, str]:
    """Bounded idempotency log: sid -> owner capability, no transcript rewrite."""
    registry = getattr(request.app.state, "ended_voice_sessions", None)
    if registry is None:
        registry = {}
        request.app.state.ended_voice_sessions = registry
    return registry


def _remember_ended(request: Request, session_id: str, owner: str) -> None:
    registry = _ended_registry(request)
    registry[session_id] = owner
    while len(registry) > 64:
        registry.pop(next(iter(registry)))


def _clear_lease(request: Request) -> None:
    request.app.state.active_session_id = None
    request.app.state.active_session_account = None
    request.app.state.active_session_owner = ""
    request.app.state.active_session_doc_lease = ""
    request.app.state.active_session_briefing = None
    request.app.state.active_session_last_seen = 0.0


def _voice_account(request: Request) -> str | None:
    identity = getattr(request.app.state, "identity_application", None)
    if identity is not None and (identity.settings.enabled or identity.settings.local_enabled):
        verify_same_origin(request)
        return get_current_principal(request).owner_id
    return None


@router.post("/voice/sessions")
def start_session(request: Request, body: dict[str, Any] | None = None) -> dict[str, Any]:
    data = body or {}
    account = _voice_account(request)
    user_id = account or (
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
    owner = _owner_token(data) or str(uuid.uuid4())
    doc = _doc_lease(data) or str(uuid.uuid4())

    lock = _guard(request)
    with lock:
        active = _active_session(request)
        if active is not None:
            # Only the exact document that started this lease may repeat start.
            if _lease_matches(request, data) and request.app.state.active_session_account == account:
                briefing = getattr(request.app.state, "active_session_briefing", None)
                if briefing is None:
                    recovered = request.app.state.application_voice.get_briefing(str(active))
                    briefing = _briefing_dict(recovered) if recovered is not None else {
                        "topic": str(topic_id), "target_phrases": [], "habit_focus": None
                    }
                _touch(request)
                return _start_payload(str(active), briefing, owner, doc)
            raise HTTPException(
                status_code=409,
                detail="a voice session is owned by another document; resume explicitly",
            )
        try:
            briefing, session_id = request.app.state.application_voice.start_session(
                str(user_id), str(topic_id)
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - infra
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        briefing_dict = _briefing_dict(briefing)
        request.app.state.active_session_id = session_id
        request.app.state.active_session_account = account
        request.app.state.active_session_owner = owner
        request.app.state.active_session_doc_lease = doc
        request.app.state.active_session_briefing = briefing_dict
        request.app.state.voice_turn_lock = asyncio.Lock()
        _touch(request)

    return _start_payload(session_id, briefing_dict, owner, doc)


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


@router.post("/voice/sessions/resume")
def resume_session(request: Request, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Non-destructive recovery of a lease whose document has gone away.

    Refuses while a live document still holds the lease, so a duplicated tab
    (which inherits sessionStorage but not the memory-only document lease)
    cannot take over the original tab's session.
    """
    data = body or {}
    account = _voice_account(request)
    owner = _owner_token(data)
    if not owner:
        raise HTTPException(status_code=403, detail="owner capability required to resume")
    with _guard(request):
        active = _active_session(request)
        if (
            active is None
            or owner != getattr(request.app.state, "active_session_owner", "")
            or request.app.state.active_session_account != account
        ):
            raise HTTPException(status_code=404, detail="no owned session to resume")
        last_seen = float(getattr(request.app.state, "active_session_last_seen", 0.0))
        if time.monotonic() - last_seen < VOICE_DOC_LIVENESS_SECONDS:
            raise HTTPException(
                status_code=409, detail="session is still owned by an open document"
            )
        # Explicit takeover: a fresh memory-only document lease is issued here.
        doc = str(uuid.uuid4())
        briefing = getattr(request.app.state, "active_session_briefing", None)
        if briefing is None:
            recovered = request.app.state.application_voice.get_briefing(str(active))
            briefing = _briefing_dict(recovered) if recovered is not None else {
                "topic": "travel", "target_phrases": [], "habit_focus": None
            }
        request.app.state.active_session_doc_lease = doc
        _touch(request)
        return _start_payload(str(active), briefing, owner, doc)


@router.post("/voice/sessions/{session_id}/heartbeat")
def heartbeat(
    request: Request, session_id: str, body: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Authoritative liveness/terminal signal for clearing stale UI state."""
    with _guard(request):
        if (
            _active_session(request) is not None
            and str(_active_session(request)) == session_id
            and _lease_matches(request, body or {})
        ):
            _touch(request)
            return {"session_id": session_id, "active": True}
    return {"session_id": session_id, "active": False}


@router.post("/voice/sessions/{session_id}/end-agent")
def agent_end_session(request: Request, session_id: str) -> dict[str, Any]:
    """Server-to-server terminal callback. Disabled unless a server-only
    credential is configured; never accepts owner data from the browser."""
    configured = os.getenv(AGENT_TOKEN_ENV, "")
    if not configured:
        raise HTTPException(status_code=404, detail="agent end callback is not configured")
    provided = request.headers.get(AGENT_TOKEN_HEADER, "")
    if not hmac.compare_digest(provided, configured):
        raise HTTPException(status_code=403, detail="agent credential rejected")
    with _guard(request):
        if _active_session(request) is None or str(_active_session(request)) != session_id:
            return {"session_id": session_id, "ended": False}
        try:
            request.app.state.application_voice.end_session(session_id)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        _remember_ended(request, session_id, "")
        _clear_lease(request)
    return {"session_id": session_id, "ended": True}


@router.post("/voice/sessions/{session_id}/end")
def end_session(
    request: Request, session_id: str, body: dict[str, Any] | None = None
) -> dict[str, Any]:
    data = body or {}
    owner, doc = _credentials(data)
    # Every public caller, with or without browser headers, must present both
    # the owner capability and the live document lease. No header exception.
    with _guard(request):
        active = _active_session(request)
        if active is not None and str(active) == session_id:
            if not owner or not doc:
                raise HTTPException(
                    status_code=403, detail="owner and document lease required to end a session"
                )
            if not _lease_matches(request, data):
                raise HTTPException(
                    status_code=403, detail="voice session is owned by another document"
                )
            try:
                request.app.state.application_voice.end_session(session_id)
            except Exception as exc:  # noqa: BLE001
                raise HTTPException(status_code=500, detail=str(exc)) from exc
            _remember_ended(request, session_id, owner)
            _clear_lease(request)
            return {"session_id": session_id, "ended": True, "owner_token": owner}
        # A repeat end by the same owner/document is a no-op: no duplicate row,
        # no change to whichever lease is active now.
        if owner and doc and _ended_registry(request).get(session_id) == owner:
            return {"session_id": session_id, "ended": True}
        raise HTTPException(status_code=404, detail="no active voice session with that id")


@router.websocket("/voice/sessions/{session_id}")
async def voice_turns(websocket: WebSocket, session_id: str) -> None:
    app = websocket.app
    av = app.state.application_voice
    query = dict(websocket.query_params)
    owner, doc = _credentials(query)
    # Join-guard: only the exact owning document may attach.
    if (
        getattr(app.state, "active_session_id", None) != session_id
        or not owner
        or not doc
        or owner != getattr(app.state, "active_session_owner", "")
        or doc != getattr(app.state, "active_session_doc_lease", "")
    ):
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
                    _remember_ended(websocket, session_id, owner)
                    _clear_lease(websocket)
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
