from __future__ import annotations

from english_learning_api.application.application_xray import ApplicationXray
from english_learning_api.domain.transcript import Cue
from english_learning_api.infra.db import reset_db_engine_for_tests
from db.models import Session as SessionRow


def _seed(factory, session_id: str, transcript: str, manifest: str | None = None) -> None:
    with factory() as session:
        row = SessionRow(
            user_id="u1",
            session_id=session_id,
            topic_id="travel",
            started_at=__import__("datetime").datetime.now(),
            transcript=transcript,
            audio_manifest=manifest,
        )
        session.add(row)
        session.commit()


def test_build_scorecard_returns_scorecard() -> None:
    factory = reset_db_engine_for_tests()
    sid = "sess-1"
    _seed(factory, sid, "It was good. Really good work.")
    app = ApplicationXray(session_factory=factory, g2p=lambda w: w)
    scorecard = app.build_scorecard(sid)
    assert scorecard.session_id == sid
    assert len(scorecard.sentence_upgrades) >= 1


def test_build_scorecard_empty_transcript() -> None:
    factory = reset_db_engine_for_tests()
    sid = "sess-empty"
    _seed(factory, sid, "")
    app = ApplicationXray(session_factory=factory, g2p=lambda w: w)
    scorecard = app.build_scorecard(sid)
    assert scorecard.session_id == sid


def test_build_scorecard_recovers_target_phrases_from_manifest() -> None:
    import json

    factory = reset_db_engine_for_tests()
    sid = "sess-2"
    _seed(factory, sid, "On the other hand, I think it is fine.", json.dumps(["on the other hand"]))
    app = ApplicationXray(session_factory=factory, g2p=lambda w: w)
    scorecard = app.build_scorecard(sid)
    assert scorecard.target_phrase_hit_rate == 1.0


def test_positional_constructor() -> None:
    factory = reset_db_engine_for_tests()
    sid = "sess-3"
    _seed(factory, sid, "It was good.")
    app = ApplicationXray(factory, lambda w: w)
    scorecard = app.build_scorecard(sid)
    assert scorecard.session_id == sid


def test_default_g2p_used() -> None:
    factory = reset_db_engine_for_tests()
    sid = "sess-4"
    _seed(factory, sid, "It was good.")
    app = ApplicationXray(session_factory=factory)
    scorecard = app.build_scorecard(sid)
    assert scorecard.session_id == sid