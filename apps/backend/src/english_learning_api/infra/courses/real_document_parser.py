"""Magic-byte dispatch over the pinned real-format adapters.

Only digitally-born PDF/PPTX bytes are accepted. There is no OCR, no model
call and no file/network I/O: text comes from in-memory staged bytes, and the
selected adapter raises the domain's typed ``ExtractionError`` on failure.
"""
from __future__ import annotations

from english_learning_api.domain.courses import DocumentParser, ExtractionError

from .pdf_parser import PdfDocumentParser
from .pptx_parser import PptxDocumentParser


class RealDocumentParser:
    """Implement ``DocumentParser`` with the pinned pypdf/python-pptx adapters."""

    def __init__(
        self,
        pdf_parser: PdfDocumentParser | None = None,
        pptx_parser: PptxDocumentParser | None = None,
    ) -> None:
        self._pdf = pdf_parser or PdfDocumentParser()
        self._pptx = pptx_parser or PptxDocumentParser()

    def extract(self, raw: bytes) -> tuple[str, ...]:
        """Return ordered text slices for a recognised real format.

        Raises:
            ExtractionError: ``invalid_format`` or ``extraction_empty``.
        """
        if raw.startswith(b'%PDF-'):
            return self._pdf.extract(raw)
        if raw.startswith(b'PK\x03\x04'):
            return self._pptx.extract(raw)
        raise ExtractionError('invalid_format')


__all__ = ['RealDocumentParser']
