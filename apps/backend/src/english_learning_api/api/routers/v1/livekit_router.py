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

# This endpoint is an intentionally unauthenticated legacy development spike.
# Default to DISABLED, including on laptops, until a production authenticated
# session-owner + room authorization implementation replaces this route.
_DEV_TOKEN_OPT_IN = "I_ACKNOWLEDGE_UNAUTHENTICATED_LOCAL_ONLY"


def _dev_token_endpoint_allowed() -> bool:
    mode = os.environ.get("VOICE_DEPLOYMENT_MODE", "").strip().lower()
    explicit = os.environ.get("VOICE_ENABLE_INSECURE_LIVEKIT_DEV_TOKEN", "")
    environment = os.environ.get("ENVIRONMENT", "").strip().lower()
    return (
        mode == "local"
        and explicit == _DEV_TOKEN_OPT_IN
        and environment not in {"production", "prod", "staging", "stage"}
    )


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

    Unauthenticated by design in LK-1 and therefore fail-closed by default.
    For **local research only**, explicit mode+opt-in may unlock the spike.
    Production authorization/room ownership must be implemented separately
    before this becomes a deployable endpoint.
    """
    if not _dev_token_endpoint_allowed():
        raise HTTPException(
            status_code=403,
            detail="Unauthenticated LiveKit dev tokens are disabled. "
                   "Use a separately reviewed authenticated token service.",
        )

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
