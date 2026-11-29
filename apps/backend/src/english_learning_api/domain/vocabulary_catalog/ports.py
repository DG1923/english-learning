from __future__ import annotations

from typing import Protocol, runtime_checkable

from english_learning_api.domain.vocabulary_catalog.models import (
    CatalogAudioAsset,
    CatalogCard,
    CatalogQuery,
)


class VocabularyCatalogError(Exception):
    """Base class for every failure in the vocabulary catalog domain."""


class InvalidCatalogFilterError(VocabularyCatalogError):
    """Raised when a catalog filter or word_id is malformed or unsupported."""


class InvalidPaginationError(VocabularyCatalogError):
    """Raised when pagination bounds (limit/offset) are invalid or unbounded."""


class CatalogCardNotFoundError(VocabularyCatalogError):
    """Raised when a requested ``word_id`` does not exist in the catalog."""


class CatalogDataIntegrityError(VocabularyCatalogError):
    """Raised when a catalog record violates provenance or required-field invariants."""


@runtime_checkable
class VocabularyCatalogRepository(Protocol):
    """Read-only port for curated vocabulary cards. Implemented in ``infra``."""

    def query_cards(self, query: CatalogQuery) -> tuple[tuple[CatalogCard, ...], int]:
        """Return ``(page_cards, total_matching)`` in deterministic order."""
        ...

    def get_card(self, word_id: str) -> CatalogCard | None:
        """Return a single card by ``word_id``, or ``None`` if absent."""
        ...


@runtime_checkable
class CatalogAudioProvider(Protocol):
    """Provides playable pronunciation audio bytes for a catalog card."""

    def get_audio(self, card: CatalogCard) -> CatalogAudioAsset:
        """Return encoded audio bytes for ``card``."""
        ...
