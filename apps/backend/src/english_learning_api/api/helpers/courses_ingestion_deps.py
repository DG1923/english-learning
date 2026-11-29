"""#100 boundary helper: the only owner accepted by the Courses API."""
from __future__ import annotations

from english_learning_api.domain.courses import CourseOwner
from english_learning_api.domain.identity.models import Principal


def verified_course_owner(principal: Principal) -> CourseOwner:
    """Build the ingestion owner from the verified #72 principal alone."""
    return CourseOwner(owner_id=principal.owner_id)


__all__ = ['verified_course_owner']
