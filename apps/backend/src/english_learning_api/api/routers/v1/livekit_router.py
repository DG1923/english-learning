"""LiveKit join tokens scoped to the current authenticated voice session.

Mint logic mirrors the spike-proven stdlib HS256 minter. The JWT ``video``
claim is the join grant — the legacy flat ``grants`` shape fails with 401
against LiveKit Cloud and must not be used.
"""
from __future__ import annotations

import json
import os
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from livekit.api import AccessToken, RoomAgentDispatch, RoomConfiguration, VideoGrants
from pydantic import BaseModel

from english_learning_api.api.helpers.identity_deps import get_current_owner_id, verify_same_origin
from english_learning_api.api.routers.v1.voice_router import _guard, _lease_matches

router = APIRouter(prefix="", tags=["livekit"])

TOKEN_TTL_SECONDS = 6 * 3600


class LiveKitTokenRequest(BaseModel):
    room: str
    owner_token: str
    doc_lease: str


def mint_livekit_token(identity: str, room: str, ttl: int = TOKEN_TTL_SECONDS,
                       key: str = "", secret: str = "") -> str:
    """Mint a join token that dispatches the local voice tutor into the room."""
    key = key or os.environ.get("LIVEKIT_API_KEY", "")
    secret = secret or os.environ.get("LIVEKIT_API_SECRET", "")
    if not key or not secret:
        raise ValueError(
            "missing LIVEKIT_API_KEY/LIVEKIT_API_SECRET"
        )
    return (
        AccessToken(key, secret)
        .with_identity(identity)
        .with_ttl(timedelta(seconds=ttl))
        .with_grants(VideoGrants(
            room_join=True, room=room, can_publish=True,
            can_subscribe=True, can_publish_data=True,
        ))
        .with_room_config(RoomConfiguration(agents=[RoomAgentDispatch(
            agent_name="english-voice-tutor",
            metadata=json.dumps({"session_id": room, "user_id": identity.removeprefix("user-")}),
        )]))
        .to_jwt()
    )


@router.post("/livekit/token", dependencies=[Depends(verify_same_origin)])
def create_livekit_token(
    body: LiveKitTokenRequest,
    request: Request,
    account: str = Depends(get_current_owner_id),
) -> dict[str, Any]:
    from english_learning_api.shared.settings.load import load_settings

    with _guard(request):
        state = request.app.state
        if (
            state.active_session_id != body.room
            or state.active_session_account != account
            or not _lease_matches(request, body.model_dump())
        ):
            raise HTTPException(status_code=404, detail="Voice session not found")
        lk = load_settings().livekit
        identity = f"user-{account}"
        try:
            token = mint_livekit_token(identity, body.room, key=lk.api_key, secret=lk.api_secret)
        except ValueError as exc:
            raise HTTPException(status_code=503, detail="Voice transport is unavailable") from exc
    return {
        "token": token,
        "url": lk.public_url or lk.url,
        "room": body.room,
        "identity": identity,
    }
