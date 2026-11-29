from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.vocabulary_catalog import (
    CURATED_TAG_POLICY,
    CatalogAudioAsset,
    CatalogAudioProvider,
    CatalogCard,
    CatalogCardNotFoundError,
    CatalogDataIntegrityError,
    CatalogPage,
    InvalidCatalogFilterError,
    InvalidPaginationError,
    VocabularyCatalogInput,
    VocabularyCatalogRepository,
    VocabularyCatalogService,
)
from english_learning_api.infra.catalog_audio.errors import CatalogAudioError
from english_learning_api.infra.db.errors import DbApiError
from english_learning_api.shared.exception import (
    InfrastructureException,
    NotFoundException,
    ValidationException,
)
from english_learning_api.shared.settings.vocabulary_catalog import (
    VocabularyCatalogSetting,
)

__all__ = ["ApplicationVocabularyCatalog"]


@dataclass
class ApplicationVocabularyCatalog:
    """Use-case orchestration for the S04 curated vocabulary catalog."""

    session_factory: sessionmaker[Session]
    repository_factory: Callable[[Session], VocabularyCatalogRepository]
    audio_provider: CatalogAudioProvider
    settings: VocabularyCatalogSetting

    def _build_service(self, session: Session) -> VocabularyCatalogService:
        return VocabularyCatalogService(
            repository=self.repository_factory(session),
            audio_provider=self.audio_provider,
            settings=self.settings,
        )

    def list_cards(
        self,
        *,
        exam: str | None = None,
        cefr: str | None = None,
        topic: str | None = None,
        q: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> CatalogPage:
        """Return a filtered, deterministically ordered, bounded page of cards."""
        inputs = VocabularyCatalogInput(
            exam=exam,
            cefr=cefr,
            topic=topic,
            q=q,
            limit=limit,
            offset=offset,
        )
        try:
            with self.session_factory() as session:
                return self._build_service(session).process(inputs)
        except (InvalidCatalogFilterError, InvalidPaginationError) as exc:
            raise ValidationException(str(exc)) from exc
        except (CatalogDataIntegrityError, DbApiError) as exc:
            raise InfrastructureException(str(exc)) from exc

    def get_card(self, word_id: str) -> CatalogCard:
        """Return one catalog card by stable ``word_id``."""
        try:
            with self.session_factory() as session:
                return self._build_service(session).get_card(word_id)
        except InvalidCatalogFilterError as exc:
            raise ValidationException(str(exc)) from exc
        except CatalogCardNotFoundError as exc:
            raise NotFoundException(str(exc)) from exc
        except (CatalogDataIntegrityError, DbApiError) as exc:
            raise InfrastructureException(str(exc)) from exc

    @property
    def tag_policy(self) -> str:
        """Return the canonical curated-tag non-equivalence policy string."""
        return CURATED_TAG_POLICY

    def get_audio(self, word_id: str) -> CatalogAudioAsset:
        """Return playable pronunciation audio bytes for ``word_id``."""
        try:
            with self.session_factory() as session:
                return self._build_service(session).get_audio(word_id)
        except InvalidCatalogFilterError as exc:
            raise ValidationException(str(exc)) from exc
        except CatalogCardNotFoundError as exc:
            raise NotFoundException(str(exc)) from exc
        except (CatalogDataIntegrityError, CatalogAudioError, DbApiError) as exc:
            raise InfrastructureException(str(exc)) from exc
