"""S09 #86 boundary helpers: verified owner and bounded list limit.

Routers import only this helper, never a domain module directly.
"""
from __future__ import annotations

from english_learning_api.domain.identity.models import Principal
from english_learning_api.domain.shadowing_library import (
    MAX_LIST_LIMIT,
    LibraryOwner,
)

LIBRARY_LIMIT = MAX_LIST_LIMIT

__all__ = ["LIBRARY_LIMIT", "verified_library_owner"]


def verified_library_owner(principal: Principal) -> LibraryOwner:
    """The only owner accepted by the library API: the verified #72 principal."""
    return LibraryOwner(owner_id=principal.owner_id)
