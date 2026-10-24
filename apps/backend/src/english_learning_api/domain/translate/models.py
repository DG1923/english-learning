from __future__ import annotations

from pydantic import ConfigDict
from pydantic import Field

from english_learning_api.shared.base_model import BaseModel


class TranslateInput(BaseModel):
    """Input of the translate service.

    Attributes:
        text: Source text to translate.
        max_chars: Maximum allowed length of the normalized source text.
        source: Source language code.
        target: Target language code.
    """

    model_config = ConfigDict(frozen=True)

    text: str
    max_chars: int = Field(default=2000, gt=0)
    source: str = "en"
    target: str = "vi"


class TranslateOutput(BaseModel):
    """Output of the translate service.

    Attributes:
        text: Translated text.
    """

    model_config = ConfigDict(frozen=True, populate_by_name=True)

    text: str = Field(alias="vi")

    @property
    def vi(self) -> str:
        return self.text