from __future__ import annotations

from pydantic import BaseModel as _PydanticBaseModel


class BaseModel(_PydanticBaseModel):
    """Base class for all Pydantic models in this service."""
