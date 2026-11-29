from __future__ import annotations

from pydantic import ConfigDict, Field

from english_learning_api.domain.vocabulary_catalog.helpers import (
    validate_card_provenance,
    validate_query,
    validate_word_id,
)
from english_learning_api.domain.vocabulary_catalog.models import (
    CURATED_TAG_POLICY,
    SORT_ORDER_SPEC,
    CatalogAudioAsset,
    CatalogCard,
    CatalogPage,
)
from english_learning_api.domain.vocabulary_catalog.ports import (
    CatalogAudioProvider,
    CatalogCardNotFoundError,
    VocabularyCatalogRepository,
)
from english_learning_api.shared.base_model import BaseModel
from english_learning_api.shared.settings.vocabulary_catalog import (
    VocabularyCatalogSetting,
)


class VocabularyCatalogInput(BaseModel):
    """Input for querying the curated vocabulary catalog.

    Attributes:
        exam: Optional independent exam tag filter (``TOEIC`` or ``IELTS``).
        cefr: Optional independent CEFR practice filter (``B1`` or ``B2``).
        topic: Optional topic slug filter.
        q: Optional search substring.
        limit: Optional page size within configured bounds.
        offset: Zero-based page offset.
    """

    model_config = ConfigDict(frozen=True)

    exam: str | None = None
    cefr: str | None = None
    topic: str | None = None
    q: str | None = None
    limit: int | None = None
    offset: int = 0


class VocabularyCatalogService(BaseModel):
    """Serve sourced curated vocabulary cards with independent filters.

    Attributes:
        repository: Read-only catalog repository Port.
        audio_provider: Pronunciation audio asset Port.
        settings: Configurable pagination and query bounds.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    repository: VocabularyCatalogRepository
    audio_provider: CatalogAudioProvider
    settings: VocabularyCatalogSetting = Field(default_factory=VocabularyCatalogSetting)

    def process(self, inputs: VocabularyCatalogInput) -> CatalogPage:
        """Query the catalog with independent filters and bounded pagination."""
        query = validate_query(
            exam=inputs.exam,
            cefr=inputs.cefr,
            topic=inputs.topic,
            q=inputs.q,
            limit=inputs.limit,
            offset=inputs.offset,
            settings=self.settings,
        )
        items, total = self.repository.query_cards(query)
        for card in items:
            validate_card_provenance(card)

        has_more = (query.offset + len(items)) < total
        next_offset = (query.offset + len(items)) if has_more else None
        is_empty = len(items) == 0
        empty_reason: str | None = None
        if is_empty:
            empty_reason = "no_matching_cards" if total == 0 else "offset_past_end"

        return CatalogPage(
            items=items,
            total=total,
            limit=query.limit,
            offset=query.offset,
            has_more=has_more,
            next_offset=next_offset,
            is_empty=is_empty,
            empty_reason=empty_reason,
            exam=query.exam,
            cefr=query.cefr,
            topic=query.topic,
            q=query.q,
            sort_by=SORT_ORDER_SPEC,
            max_limit=self.settings.max_limit,
            tag_policy=CURATED_TAG_POLICY,
        )

    def get_card(self, word_id: str) -> CatalogCard:
        """Fetch a single validated catalog card by stable ``word_id``."""
        normalized_id = validate_word_id(word_id)
        card = self.repository.get_card(normalized_id)
        if card is None:
            raise CatalogCardNotFoundError(f"catalog card not found: {normalized_id}")
        validate_card_provenance(card)
        return card

    def get_audio(self, word_id: str) -> CatalogAudioAsset:
        """Fetch playable pronunciation audio bytes for a catalog card."""
        card = self.get_card(word_id)
        return self.audio_provider.get_audio(card)
