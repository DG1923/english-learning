"""LK-1: dev-only LiveKit join-token endpoint.

Mint logic mirrors the spike-proven stdlib HS256 minter. The JWT ``video``
claim is the join grant — the legacy flat ``grants`` shape fails with 401
against LiveKit Cloud and must not be used.
"""
from __future__ import annotations

import json
import os
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, HTTPException
from livekit.api import AccessToken, RoomAgentDispatch, RoomConfiguration, VideoGrants
from pydantic import BaseModel

router = APIRouter(prefix="", tags=["livekit"])

TOKEN_TTL_SECONDS = 6 * 3600


class LiveKitTokenRequest(BaseModel):
    user_id: str
    room: str


def mint_livekit_token(identity: str, room: str, ttl: int = TOKEN_TTL_SECONDS,
                       key: str = "", secret: str = "") -> str:
    """Mint a join token that dispatches the local voice tutor into the room."""
    key = key or os.environ.get("LIVEKIT_API_KEY", "")
    secret = secret or os.environ.get("LIVEKIT_API_SECRET", "")
    if not key or not secret:
        raise ValueError(
            "missing LIVEKIT_API_KEY/LIVEKIT_API_SECRET "
            "(dev-only endpoint, see deploy/.env.example)"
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


@router.post("/livekit/token")
def create_livekit_token(body: LiveKitTokenRequest) -> dict[str, Any]:
    """Dev-only: mint a join token for ``room`` (room = WS session_id).

    No auth by design in LK-1 (see ticket risk note) — LK-3 must add
    auth/room-mapping before any production use.
    """
    from english_learning_api.shared.settings.load import load_settings

    lk = load_settings().livekit
    identity = f"user-{body.user_id}"
    try:
        token = mint_livekit_token(identity, body.room, key=lk.api_key, secret=lk.api_secret)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {
        "token": token,
        "url": lk.public_url or lk.url,
        "room": body.room,
        "identity": identity,
    }
