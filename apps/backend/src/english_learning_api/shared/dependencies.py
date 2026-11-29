from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import Any, Callable

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.application.courses_ingestion_application import (
    ApplicationCoursesIngestion,
)
from english_learning_api.application.courses_ingestion_worker_application import (
    ApplicationCoursesIngestionWorker,
)
from english_learning_api.application.courses_worker_loop import CoursesWorkerLoop
from english_learning_api.application.identity_application import IdentityApplication
from english_learning_api.application.local_account_application import (
    LocalAccountApplication,
)
from english_learning_api.application.review_application import ApplicationReview
from english_learning_api.application.shadowing_library_application import (
    ApplicationShadowingLibrary,
)
from english_learning_api.application.translate_application import ApplicationTranslate
from english_learning_api.application.vocabulary_catalog_application import (
    ApplicationVocabularyCatalog,
)
from english_learning_api.application.voice_application import ApplicationVoice
from english_learning_api.application.xray_application import ApplicationXray
from english_learning_api.application.ytdlp_application import ApplicationYtdlp
from english_learning_api.domain.review import SystemUtcClock
from english_learning_api.domain.voice import ContextWindow
from english_learning_api.infra.audio.audio_store import AudioStore
from english_learning_api.infra.catalog_audio import TtsCatalogAudioProvider
from english_learning_api.infra.courses import RealDocumentParser, SyntheticDocumentParser
from english_learning_api.infra.db.catalog_seed import ensure_catalog_seeded
from english_learning_api.infra.db.courses_ingestion_store import (
    SqliteCoursesIngestionStore,
)
from english_learning_api.infra.db.crud.vocabulary_catalog import (
    SqliteVocabularyCatalogRepository,
)
from english_learning_api.infra.db.review_store import SqliteReviewStore
from english_learning_api.infra.db.shadowing_library_store import (
    SqliteShadowingLibraryStore,
)
from english_learning_api.infra.ipa.ipa_g2p import g2p as _g2p
from english_learning_api.infra.identity.oidc_client import AuthlibOidcClient
from english_learning_api.infra.identity.session_store import SqlAlchemyIdentityStore
from english_learning_api.infra.local_account.argon2_hasher import Argon2PasswordHasher
from english_learning_api.infra.local_account.local_account_store import (
    SqlAlchemyLocalAccountStore,
)
from english_learning_api.infra.llm.llm_langchain import LangChainLlm
from english_learning_api.infra.memory.memory_sqlite import SqliteMemory
from english_learning_api.infra.tts.tts_http import HttpTts
from english_learning_api.shared.settings.load import load_settings
from english_learning_api.shared.settings.settings import Settings


def _session_factory(settings: Settings) -> Callable[[Session], Session]:
    from english_learning_api.infra.db.db import get_session_factory

    return get_session_factory()


def _build_llm(settings: Settings) -> Any | None:
    llm = settings.llm
    if not llm.url:
        return None
    try:
        return LangChainLlm(
            base_url=llm.url,
            api_key=llm.key or "",
            model=llm.model or "",
        )
    except Exception:  # pragma: no cover - defensive
        return None


def _build_tts(settings: Settings) -> Any | None:
    tts = settings.tts
    try:
        if tts.url:
            return HttpTts(
                base_url=tts.url,
                api_key=tts.key or "",
                default_voice=tts.voice or "alloy",
            )
        # Prefer a local, free edge-tts synthesizer when no HTTP TTS endpoint
        # is configured. Keeps the voice agent working in dev mode ($0).
        from english_learning_api.infra.tts.edge_tts import EdgeTts

        return EdgeTts()
    except Exception:  # pragma: no cover - defensive
        return None


def _build_memory(session_factory: Callable[[Session], Session]) -> Any | None:
    try:
        return SqliteMemory(session_factory)
    except Exception:  # pragma: no cover - fallback when db unavailable
        return None


@dataclass
class AppContainer:
    """Composition root: wires Settings into applications (constructor DI).

    Dependencies flow top-down — nothing reads ``os.environ`` or global
    state down here. ``load_settings()`` (a cached singleton) is the only
    entry point that touches the environment.
    """

    settings: Settings = field(default_factory=load_settings)
    session_factory: Callable[[Session], Session] | None = None

    ytdlp_application: ApplicationYtdlp = field(init=False)
    translate_application: ApplicationTranslate = field(init=False)
    vocabulary_catalog_application: ApplicationVocabularyCatalog = field(init=False)
    voice_application: ApplicationVoice = field(init=False)
    xray_application: ApplicationXray = field(init=False)
    identity_application: IdentityApplication = field(init=False)
    local_account_application: LocalAccountApplication = field(init=False)
    review_application: ApplicationReview = field(init=False)
    shadowing_library_application: ApplicationShadowingLibrary = field(init=False)
    courses_ingestion_store: SqliteCoursesIngestionStore = field(init=False)
    courses_ingestion_application: ApplicationCoursesIngestion = field(init=False)
    courses_ingestion_worker: ApplicationCoursesIngestionWorker = field(init=False)
    courses_worker_loop: CoursesWorkerLoop = field(init=False)
    audio_store: AudioStore = field(init=False)

    def __post_init__(self) -> None:
        factory = self.session_factory or _session_factory(self.settings)
        self.session_factory = factory
        memory = _build_memory(factory)
        speech_url = os.environ.get("VOICE_SPEECH_URL")
        if speech_url:
            from english_learning_api.infra.tts.pocket_speech import PocketSpeech

            speech = PocketSpeech(speech_url)
        else:
            speech = None
        tts = _build_tts(self.settings)
        catalog_settings = self.settings.vocabulary_catalog
        self.ytdlp_application = ApplicationYtdlp(session_factory=factory)
        self.translate_application = ApplicationTranslate(session_factory=factory)
        with factory() as session:
            ensure_catalog_seeded(session)
        self.vocabulary_catalog_application = ApplicationVocabularyCatalog(
            session_factory=factory,
            repository_factory=SqliteVocabularyCatalogRepository,
            audio_provider=TtsCatalogAudioProvider(
                tts=tts,
                cache_dir=catalog_settings.audio_cache_dir or None,
                voice=catalog_settings.audio_voice or None,
                sample_rate=catalog_settings.audio_sample_rate,
            ),
            settings=catalog_settings,
        )
        self.voice_application = ApplicationVoice(
            session_factory=factory,
            llm=_build_llm(self.settings),
            tts=tts,
            memory=memory,
            context=ContextWindow,
        )
        self.voice_application.speech = speech
        self.xray_application = ApplicationXray(
            session_factory=factory,
            g2p=_g2p,
            memory=memory,
        )
        identity_settings = self.settings.identity
        identity_settings.validate_configuration()
        identity_store = SqlAlchemyIdentityStore(factory)
        oidc_client = (
            AuthlibOidcClient(identity_settings) if identity_settings.enabled else None
        )
        self.identity_application = IdentityApplication(
            settings=identity_settings,
            store=identity_store,
            oidc_client=oidc_client,
        )
        # #95 — same settings/session store; routes are mounted only when the
        # default-off local flag is explicitly enabled.
        self.local_account_application = LocalAccountApplication(
            settings=identity_settings,
            accounts=SqlAlchemyLocalAccountStore(factory),
            hasher=Argon2PasswordHasher(),
            sessions=identity_store,
        )
        self.review_application = ApplicationReview(
            session_factory=factory,
            catalog_repository_factory=SqliteVocabularyCatalogRepository,
            store=SqliteReviewStore(factory),
            clock=SystemUtcClock(),
        )
        self.shadowing_library_application = ApplicationShadowingLibrary(
            store=SqliteShadowingLibraryStore(factory)
        )
        courses_settings = self.settings.courses
        self.courses_ingestion_store = SqliteCoursesIngestionStore(
            session_factory=factory,
            staging_root=Path(courses_settings.staging_dir),
            max_doc_bytes=courses_settings.max_doc_bytes,
            max_staged_per_owner=courses_settings.max_staged_per_owner,
            max_attempts=courses_settings.max_attempts,
            lease_seconds=courses_settings.lease_seconds,
        )
        self.courses_ingestion_application = ApplicationCoursesIngestion(
            store=self.courses_ingestion_store,
            settings=courses_settings,
        )
        parser = (
            RealDocumentParser()
            if courses_settings.parser_mode == 'real'
            else SyntheticDocumentParser()
        )
        self.courses_ingestion_worker = ApplicationCoursesIngestionWorker(
            store=self.courses_ingestion_store,
            parser=parser,
            worker_id='courses-worker-local',
            settings=courses_settings,
        )
        self.courses_worker_loop = CoursesWorkerLoop(
            worker=self.courses_ingestion_worker,
            poll_seconds=courses_settings.poll_seconds,
        )
        self.audio_store = AudioStore(root_dir="./audio_store", retention_days=7)


def get_container(settings: Settings | None = None) -> AppContainer:
    """Build the composition root (tests pass explicit Settings)."""
    return AppContainer(settings=settings or load_settings())
