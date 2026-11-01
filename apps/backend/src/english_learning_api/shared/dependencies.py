from __future__ import annotations

from typing import Any, Callable

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.application.translate_application import ApplicationTranslate
from english_learning_api.application.voice_application import ApplicationVoice
from english_learning_api.application.xray_application import ApplicationXray
from english_learning_api.application.ytdlp_application import ApplicationYtdlp
from english_learning_api.domain.voice import ContextWindow
from english_learning_api.domain.voice.ports import InMemorySessionTargets
from english_learning_api.domain.ytdlp import ServiceYtdlp
from english_learning_api.infra.audio.audio_store import AudioStore
from english_learning_api.infra.db.crud.sentences import load, save, update_vi
from english_learning_api.infra.db.crud.translations import SqlAlchemyTranslationCache
from english_learning_api.infra.ipa.ipa_g2p import g2p as _g2p
from english_learning_api.infra.llm.llm_http import HttpLlm
from english_learning_api.infra.memory.memory_sqlite import SqliteMemory
from english_learning_api.infra.translate.translate_gtx import GtxTranslator
from english_learning_api.infra.tts.tts_http import HttpTts
from english_learning_api.infra.ytdlp.ytdlp_download import YtdlpCaptionFetcher
from english_learning_api.shared.settings.load import sentence_limits_from_settings


def _session_factory(settings: dict[str, Any]) -> Callable[[], Session]:
    from english_learning_api.infra.db.db import get_session_factory

    return get_session_factory()


def _voice_cfg(settings: dict[str, Any]) -> dict[str, Any]:
    return settings.get("voice", {}) or {}


# One in-process target registry shared by the voice and xray applications
# built here, so Xray resolves same-process targets without a DB round-trip.
# (The audio_manifest column remains the durable channel.)
_SHARED_TARGETS = InMemorySessionTargets()


def get_ytdlp_application(settings: dict[str, Any]) -> ApplicationYtdlp:
    limits = sentence_limits_from_settings()

    def default_fetcher(video_id: str):  # type: ignore[no-untyped-def]
        return ServiceYtdlp(
            fetcher=YtdlpCaptionFetcher(),
            limits=limits,
        ).fetch_sentences(video_id)

    return ApplicationYtdlp(
        session_factory=_session_factory(settings),
        default_fetcher=default_fetcher,
        load_transcript=load,
        save_transcript=save,
    )


def get_translate_application(settings: dict[str, Any]) -> ApplicationTranslate:
    return ApplicationTranslate(
        session_factory=_session_factory(settings),
        default_translator=GtxTranslator(),
        make_cache=SqlAlchemyTranslationCache,
        on_saved=update_vi,
    )


def get_voice_application(settings: dict[str, Any]) -> ApplicationVoice:
    voice_cfg = _voice_cfg(settings)
    llm_cfg = voice_cfg.get("llm", {}) or {}
    tts_cfg = voice_cfg.get("tts", {}) or {}

    llm = None
    if llm_cfg.get("base_url"):
        llm = HttpLlm(
            base_url=llm_cfg.get("base_url", ""),
            api_key=llm_cfg.get("api_key", "") or "",
            model=llm_cfg.get("model", "") or "",
        )
    tts = None
    if tts_cfg.get("base_url"):
        tts = HttpTts(
            base_url=tts_cfg.get("base_url", ""),
            api_key=tts_cfg.get("api_key", "") or "",
            default_voice=tts_cfg.get("voice", "alloy") or "alloy",
        )
    else:
        # Prefer a local, free edge-tts synthesizer when no HTTP TTS endpoint
        # is configured. This keeps the voice agent working in dev mode
        # without a TTS server.
        try:
            from english_learning_api.infra.tts.edge_tts import EdgeTts

            tts = EdgeTts(voice="en-US-EmmaMultilingualNeural")
        except Exception:  # pragma: no cover
            tts = None

    return ApplicationVoice(
        session_factory=_session_factory(settings),
        llm=llm,
        tts=tts,
        memory=SqliteMemory(_session_factory(settings)),
        context=ContextWindow,
        targets=_SHARED_TARGETS,
    )


def get_xray_application(settings: dict[str, Any]) -> ApplicationXray:
    return ApplicationXray(
        session_factory=_session_factory(settings),
        g2p=_g2p,
        memory=SqliteMemory(_session_factory(settings)),
        targets=_SHARED_TARGETS,
    )


def get_audio_store(settings: dict[str, Any]) -> AudioStore:
    voice_cfg = _voice_cfg(settings)
    audio_cfg = voice_cfg.get("audio", {}) or {}
    root = audio_cfg.get("root_dir", "./audio_store")
    retention = audio_cfg.get("retention_days", 7)
    return AudioStore(root_dir=root, retention_days=retention)
