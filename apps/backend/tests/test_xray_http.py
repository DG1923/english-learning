from __future__ import annotations

from fastapi.testclient import TestClient

from english_learning_api.api.main import create_app
from english_learning_api.infra.db import reset_db_engine_for_tests
from db.models import Session as SessionRow


def test_scorecard_endpoint_returns_scorecard_json() -> None:
    reset_db_engine_for_tests()
    factory = __import__(
        "english_learning_api.infra.db", fromlist=["get_session_factory"]
    ).get_session_factory()
    sid = "sess-http-1"
    with factory() as session:
        session.add(
            SessionRow(
                user_id="u1",
                session_id=sid,
                topic_id="travel",
                started_at=__import__("datetime").datetime.now(),
                transcript="It was good. Really good work.",
            )
        )
        session.commit()

    client = TestClient(create_app())
    response = client.get(f"/api/v1/xray/{sid}")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == sid
    assert "sentence_upgrades" in data
    assert isinstance(data["sentence_upgrades"], list)


def test_scorecard_endpoint_empty_transcript() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    response = client.get("/api/v1/xray/unknown-session")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == "unknown-session"