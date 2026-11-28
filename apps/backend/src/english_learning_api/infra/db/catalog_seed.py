from __future__ import annotations

import json

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from english_learning_api.domain.vocabulary_catalog import (
    CURATED_TAG_LABEL,
    CatalogAudioRef,
    CatalogCard,
    CatalogProvenance,
    CefrLevel,
    ExamTag,
)
from english_learning_api.infra.db.errors import DbApiError
from english_learning_api.infra.db.models import CatalogWordRow

SEED_VERSION = "s04-curated-sample-v1"
_SOURCE_NAME = "English Learning S04 Curated Sample Catalog"
_SOURCE_TYPE = "original_curated"
_LICENSE = "internal-authored-no-public-license"
_VERIFIED_BY = "s04-catalog-maintainer"


def _make_card(
    *,
    word_id: str,
    word: str,
    part_of_speech: str,
    phonetic: str,
    meaning: str,
    example: str,
    topic: str,
    exam_tags: tuple[ExamTag, ...],
    cefr_level: CefrLevel,
) -> CatalogCard:
    return CatalogCard(
        word_id=word_id,
        word=word,
        part_of_speech=part_of_speech,
        phonetic=phonetic,
        meaning=meaning,
        example=example,
        topic=topic,
        exam_tags=tuple(sorted(exam_tags)),
        cefr_level=cefr_level,
        tag_label=CURATED_TAG_LABEL,
        audio=CatalogAudioRef(
            url=f"/api/v1/vocabulary/catalog/{word_id}/audio",
            mime_type="audio/wav",
            duration_ms=1900,
            source="edge_tts:en-US-AriaNeural",
        ),
        provenance=CatalogProvenance(
            source_id=SEED_VERSION,
            source_name=_SOURCE_NAME,
            source_type=_SOURCE_TYPE,
            license=_LICENSE,
            record_ref=f"catalog:s04:v1:{word_id}",
            verified_by=_VERIFIED_BY,
        ),
    )


CURATED_CATALOG_CARDS: tuple[CatalogCard, ...] = (
    # B1 - TOEIC (5)
    _make_card(
        word_id="s04-b1-agenda",
        word="agenda",
        part_of_speech="noun",
        phonetic="/əˈdʒendə/",
        meaning="A structured list of items to discuss during a meeting.",
        example="Please check the agenda before our Monday team sync begins.",
        topic="workplace",
        exam_tags=("TOEIC",),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-confirm",
        word="confirm",
        part_of_speech="verb",
        phonetic="/kənˈfɜːrm/",
        meaning="To verify that an arrangement, booking, or detail is definite.",
        example="We will email you tomorrow morning to confirm your hotel reservation.",
        topic="communication",
        exam_tags=("TOEIC",),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-invoice",
        word="invoice",
        part_of_speech="noun",
        phonetic="/ˈɪnvɔɪs/",
        meaning="A formal bill listing goods or services provided and the amount due.",
        example="The supplier sent the updated invoice after fixing the unit price.",
        topic="finance",
        exam_tags=("TOEIC",),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-itinerary",
        word="itinerary",
        part_of_speech="noun",
        phonetic="/aɪˈtɪnəreri/",
        meaning="A planned route or schedule of stops for a trip.",
        example="Our travel coordinator shared the final flight and hotel itinerary.",
        topic="travel",
        exam_tags=("TOEIC",),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-schedule",
        word="schedule",
        part_of_speech="verb",
        phonetic="/ˈskedʒuːl/",
        meaning="To arrange for an event or task to happen at a particular time.",
        example="Let us schedule a brief call on Friday to review the draft.",
        topic="workplace",
        exam_tags=("TOEIC",),
        cefr_level="B1",
    ),
    # B1 - IELTS (5)
    _make_card(
        word_id="s04-b1-commute",
        word="commute",
        part_of_speech="verb",
        phonetic="/kəˈmjuːt/",
        meaning="To travel regularly between home and work or school.",
        example="Many office workers commute by train to avoid morning traffic.",
        topic="daily_life",
        exam_tags=("IELTS",),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-flexible",
        word="flexible",
        part_of_speech="adjective",
        phonetic="/ˈfleksəbl/",
        meaning="Able to change or adapt easily to new conditions.",
        example="Flexible study hours help evening learners keep a steady routine.",
        topic="daily_life",
        exam_tags=("IELTS",),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-habitat",
        word="habitat",
        part_of_speech="noun",
        phonetic="/ˈhæbɪtæt/",
        meaning="The natural environment where a plant or animal normally lives.",
        example="Protecting coastal wetlands preserves the habitat of migratory birds.",
        topic="environment",
        exam_tags=("IELTS",),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-rural",
        word="rural",
        part_of_speech="adjective",
        phonetic="/ˈrʊrəl/",
        meaning="Relating to the countryside rather than towns or cities.",
        example="Improved bus routes have connected several rural villages to the clinic.",
        topic="environment",
        exam_tags=("IELTS",),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-survey",
        word="survey",
        part_of_speech="noun",
        phonetic="/ˈsɜːrveɪ/",
        meaning="A set of questions used to gather opinions or facts from a group.",
        example="A local library survey showed strong interest in weekend workshops.",
        topic="academic",
        exam_tags=("IELTS",),
        cefr_level="B1",
    ),
    # B1 - TOEIC + IELTS (2)
    _make_card(
        word_id="s04-b1-deadline",
        word="deadline",
        part_of_speech="noun",
        phonetic="/ˈdedlaɪn/",
        meaning="The latest date or time by which something must be completed.",
        example="All applicants must upload their summary before the Friday deadline.",
        topic="workplace",
        exam_tags=("IELTS", "TOEIC"),
        cefr_level="B1",
    ),
    _make_card(
        word_id="s04-b1-reliable",
        word="reliable",
        part_of_speech="adjective",
        phonetic="/rɪˈlaɪəbl/",
        meaning="Consistently good in quality or performance and able to be trusted.",
        example="Reliable public transit reduces stress for people traveling to work.",
        topic="communication",
        exam_tags=("IELTS", "TOEIC"),
        cefr_level="B1",
    ),
    # B2 - TOEIC (5)
    _make_card(
        word_id="s04-b2-comply",
        word="comply",
        part_of_speech="verb",
        phonetic="/kəmˈplaɪ/",
        meaning="To act in accordance with a rule, standard, or official request.",
        example="Every warehouse must comply with updated fire safety guidelines.",
        topic="workplace",
        exam_tags=("TOEIC",),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-dispatch",
        word="dispatch",
        part_of_speech="verb",
        phonetic="/dɪˈspætʃ/",
        meaning="To send off goods, messages, or staff promptly to a destination.",
        example="The fulfillment center will dispatch replacement parts before noon.",
        topic="logistics",
        exam_tags=("TOEIC",),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-inventory",
        word="inventory",
        part_of_speech="noun",
        phonetic="/ˈɪnvəntɔːri/",
        meaning="A complete stock list of items held by a business.",
        example="Staff complete a digital inventory check at the end of each quarter.",
        topic="logistics",
        exam_tags=("TOEIC",),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-negotiate",
        word="negotiate",
        part_of_speech="verb",
        phonetic="/nɪˈɡoʊʃieɪt/",
        meaning="To discuss terms formally in order to reach a mutual agreement.",
        example="Both teams met in Oslo to negotiate a two-year service contract.",
        topic="workplace",
        exam_tags=("TOEIC",),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-reimburse",
        word="reimburse",
        part_of_speech="verb",
        phonetic="/ˌriːɪmˈbɜːrs/",
        meaning="To pay back money that someone has spent on approved expenses.",
        example="Accounting will reimburse verified train fares within ten business days.",
        topic="finance",
        exam_tags=("TOEIC",),
        cefr_level="B2",
    ),
    # B2 - IELTS (5)
    _make_card(
        word_id="s04-b2-coherent",
        word="coherent",
        part_of_speech="adjective",
        phonetic="/koʊˈhɪrənt/",
        meaning="Logical, clear, and well organized so ideas fit together naturally.",
        example="Her essay presented a coherent argument supported by clear examples.",
        topic="academic",
        exam_tags=("IELTS",),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-empirical",
        word="empirical",
        part_of_speech="adjective",
        phonetic="/ɪmˈpɪrɪkl/",
        meaning="Based on observation or experiment rather than theory alone.",
        example="The urban planners relied on empirical data from traffic sensors.",
        topic="academic",
        exam_tags=("IELTS",),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-incentive",
        word="incentive",
        part_of_speech="noun",
        phonetic="/ɪnˈsentɪv/",
        meaning="Something that encourages a person or group to take a specific action.",
        example="Lower transit fares offered commuters an incentive to leave cars at home.",
        topic="finance",
        exam_tags=("IELTS",),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-mitigate",
        word="mitigate",
        part_of_speech="verb",
        phonetic="/ˈmɪtɪɡeɪt/",
        meaning="To make something harmful, unpleasant, or severe less intense.",
        example="Planting street trees helps mitigate summer heat in dense neighborhoods.",
        topic="environment",
        exam_tags=("IELTS",),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-sustainable",
        word="sustainable",
        part_of_speech="adjective",
        phonetic="/səˈsteɪnəbl/",
        meaning="Able to continue over time without exhausting natural or shared resources.",
        example="Cities are investing in sustainable water recycling for dry seasons.",
        topic="environment",
        exam_tags=("IELTS",),
        cefr_level="B2",
    ),
    # B2 - TOEIC + IELTS (2)
    _make_card(
        word_id="s04-b2-allocate",
        word="allocate",
        part_of_speech="verb",
        phonetic="/ˈæləkeɪt/",
        meaning="To distribute resources, funds, or time for a specific purpose.",
        example="The committee voted to allocate extra funds to community adult literacy.",
        topic="finance",
        exam_tags=("IELTS", "TOEIC"),
        cefr_level="B2",
    ),
    _make_card(
        word_id="s04-b2-consensus",
        word="consensus",
        part_of_speech="noun",
        phonetic="/kənˈsensəs/",
        meaning="General agreement reached among the members of a group.",
        example="After two workshops, the panel reached a consensus on the draft rubric.",
        topic="communication",
        exam_tags=("IELTS", "TOEIC"),
        cefr_level="B2",
    ),
)


def _card_to_row(card: CatalogCard) -> CatalogWordRow:
    return CatalogWordRow(
        word_id=card.word_id,
        word=card.word,
        part_of_speech=card.part_of_speech,
        phonetic=card.phonetic,
        meaning=card.meaning,
        example=card.example,
        topic=card.topic,
        exam_tags_json=json.dumps(list(card.exam_tags)),
        has_toeic="TOEIC" in card.exam_tags,
        has_ielts="IELTS" in card.exam_tags,
        cefr_level=card.cefr_level,
        tag_label=card.tag_label,
        audio_url=card.audio.url,
        audio_mime_type=card.audio.mime_type,
        audio_duration_ms=card.audio.duration_ms,
        audio_source=card.audio.source,
        provenance_json=card.provenance.model_dump_json(),
    )


def ensure_catalog_seeded(session: Session) -> int:
    """Idempotently seed curated vocabulary catalog rows into ``session``."""
    try:
        bind = session.get_bind()
        if bind is not None:
            CatalogWordRow.__table__.create(bind=bind, checkfirst=True)
        existing_rows = {
            row.word_id: row for row in session.query(CatalogWordRow).all()
        }
        inserted = 0
        updated = False
        for card in CURATED_CATALOG_CARDS:
            existing = existing_rows.get(card.word_id)
            if existing is None:
                session.add(_card_to_row(card))
                inserted += 1
            else:
                expected_provenance = card.provenance.model_dump_json()
                if existing.audio_source == "curated_local_wav":
                    existing.audio_source = card.audio.source
                    existing.audio_duration_ms = card.audio.duration_ms
                    updated = True
                if existing.provenance_json != expected_provenance:
                    existing.provenance_json = expected_provenance
                    updated = True
        if inserted or updated:
            session.commit()
        return inserted
    except SQLAlchemyError as exc:
        session.rollback()
        raise DbApiError(f"failed to seed vocabulary catalog: {exc}") from exc
