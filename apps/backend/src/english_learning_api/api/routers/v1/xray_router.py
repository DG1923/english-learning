from __future__ import annotations

import dataclasses
from typing import Any

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/api/v1", tags=["xray"])


def _scorecard_to_dict(scorecard: Any) -> dict[str, Any]:
    if dataclasses.is_dataclass(scorecard):
        return dataclasses.asdict(scorecard)
    if isinstance(scorecard, dict):
        return dict(scorecard)
    return {"value": scorecard}


@router.get("/xray/{session_id}")
def get_xray(request: Request, session_id: str) -> dict[str, Any]:
    try:
        scorecard = request.app.state.application_xray.build_scorecard(session_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    result = _scorecard_to_dict(scorecard)
    result.setdefault("session_id", session_id)
    return result