"""Application boundary for S04 #35 owner-scoped review progress.

Composes the merged catalog lookup Port, the existing ``ReviewService`` and the
existing durable ``ReviewStore``. No HTTP route, shared wiring or credential
provider is registered here; the caller passes an injected ``VerifiedOwner``
that was produced from a server-verified principal (#72).

Catalog rule: a stable ``word_id`` must resolve through the reusable catalog
lookup Port before a NEW write; an unknown ID produces an app-level not-found
result. An exact idempotent retry of a previously committed receipt is still
returned unchanged if that catalog ID can later no longer be read — the
receipt, not the catalog, is the authority for replay.

For a missing catalog ID the boundary uses the store's INTERNAL read scoped by
``(verified owner ID, canonical idempotency UUID)``. It retrieves that owner's
original receipt — not the current progress receipt for the word — so an older
exact key still replays unchanged after later reviews. Same key with a
different payload is a typed conflict; no receipt is the existing word-not-found
without any write. The read is private to the store: no public endpoint, no
global key lookup and no signal about another owner's key or record. Existing
catalog IDs still go straight to the insert-first atomic commit.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.review import (
    MAX_PROGRESS_LOOKUP_LIMIT,
    IdempotencyConflictError,
    InvalidOwnerError,
    InvalidReviewInputError,
    ProgressPage,
    ProgressRecord,
    ReviewCommitResult,
    ReviewNotFoundError,
    ReviewService,
    ReviewStore,
    ReviewStoreError,
    ReviewSubmissionInput,
    UtcClock,
    VerifiedOwner,
)
from english_learning_api.domain.vocabulary_catalog import (
    CatalogCardNotFoundError,
    VocabularyCatalogRepository,
)
from english_learning_api.infra.db.errors import DbApiError
from english_learning_api.shared.exception import (
    InfrastructureException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)

__all__ = ["ApplicationReview"]


@contextmanager
def _mapped_errors() -> Iterator[None]:
    """Translate typed domain/infra failures to the shared HTTP-mappable errors."""
    try:
        yield
    except InvalidOwnerError as exc:
        raise UnauthorizedException(str(exc)) from exc
    except (ReviewNotFoundError, CatalogCardNotFoundError) as exc:
        raise NotFoundException(str(exc)) from exc
    except InvalidReviewInputError as exc:
        raise ValidationException(str(exc)) from exc
    except (ReviewStoreError, DbApiError) as exc:
        raise InfrastructureException(str(exc)) from exc
    # IdempotencyConflictError is deliberately left typed for the future API
    # to map to 409; no shared conflict exception is supported yet.


@dataclass
class ApplicationReview:
    """Use-case orchestration for owner-scoped review progress.

    Attributes:
        session_factory: Repo-convention sessionmaker for catalog reads.
        catalog_repository_factory: Reusable catalog Port factory per session.
        store: Narrow durable review Port (same instance the service uses).
        clock: Authoritative injected UTC clock.
    """

    session_factory: sessionmaker[Session]
    catalog_repository_factory: Callable[[Session], VocabularyCatalogRepository]
    store: ReviewStore
    clock: UtcClock

    def submit(
        self, inputs: ReviewSubmissionInput, *, owner: VerifiedOwner
    ) -> ReviewCommitResult:
        """Validate catalog reference, then commit or idempotently replay.

        Args:
            inputs: Validated submission body; never carries an owner field.
            owner: Explicitly injected server-verified owner.

        Returns:
            The committed result, or the original receipt on exact replay.

        Raises:
            UnauthorizedException: ``owner`` is not a verified value object.
            NotFoundException: Unknown stable word ID with no prior receipt.
            ValidationException: Invalid injected input to the domain service.
            InfrastructureException: Catalog or store backend failed.
        """
        self._require_owner(owner)
        with _mapped_errors():
            if self._catalog_has(inputs.word_id):
                return self._service().process(inputs, owner=owner)
            return self._replay_or_not_found(inputs, owner=owner)

    def get_progress(self, word_id: str, *, owner: VerifiedOwner) -> ProgressRecord:
        """Return owner-scoped current progress for a stable catalog word."""
        self._require_owner(owner)
        with _mapped_errors():
            return self._service().get_progress(owner, word_id)

    def list_progress(
        self,
        *,
        word_ids: Sequence[str],
        owner: VerifiedOwner,
        limit: int = MAX_PROGRESS_LOOKUP_LIMIT,
    ) -> ProgressPage:
        """Return bounded owner-scoped progress in request order."""
        self._require_owner(owner)
        with _mapped_errors():
            return self._service().list_progress(owner, word_ids=word_ids, limit=limit)

    def _service(self) -> ReviewService:
        """Build the domain service; it never constructs its own adapter."""
        return ReviewService(store=self.store, clock=self.clock)

    def _catalog_has(self, word_id: str) -> bool:
        """Use the reusable catalog lookup Port, not a bespoke existence query."""
        with self.session_factory() as session:
            return self.catalog_repository_factory(session).get_card(word_id) is not None

    def _replay_or_not_found(
        self, inputs: ReviewSubmissionInput, *, owner: VerifiedOwner
    ) -> ReviewCommitResult:
        """Replay the original keyed receipt, never the word's current progress."""
        original = self.store.get_receipt(owner, inputs.idempotency_key)
        if original is not None:
            if (original.word_id, original.rating) != (inputs.word_id, inputs.rating):
                raise IdempotencyConflictError(
                    "idempotency_key already used with different payload"
                )
            return ReviewCommitResult(outcome="replayed", receipt=original)
        raise NotFoundException("word_id not found in catalog")

    @staticmethod
    def _require_owner(owner: VerifiedOwner) -> None:
        """Fail closed on raw strings and fake principals before any work."""
        if not isinstance(owner, VerifiedOwner):
            raise UnauthorizedException("owner must be a verified VerifiedOwner")
