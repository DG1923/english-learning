"""PDF text extraction adapter using the pinned ``pypdf==7.2.0`` parser.

No OCR, no model call, no file I/O: ordered text is read from in-memory staged
bytes. Library-specific exceptions are translated into the domain's typed
``ExtractionError`` before they can reach the application layer.
"""
from __future__ import annotations

import io

from pypdf import PdfReader

from english_learning_api.domain.courses import DocumentParser, ExtractionError


class PdfDocumentParser:
    """Extract ordered, non-empty text lines from a digitally-born PDF."""

    def extract(self, raw: bytes) -> tuple[str, ...]:
        """Return page-ordered lines; fail closed on a missing text layer.

        Raises:
            ExtractionError: ``invalid_format`` or ``extraction_empty``.
        """
        if not raw.startswith(b'%PDF-'):
            raise ExtractionError('invalid_format')
        try:
            reader = PdfReader(io.BytesIO(raw))
            lines = [
                line.strip()
                for page in reader.pages
                for line in (page.extract_text() or '').splitlines()
                if line.strip()
            ]
        except Exception as exc:  # library-specific error types vary by version
            raise ExtractionError('invalid_format') from exc
        if not lines:
            raise ExtractionError('extraction_empty')
        return tuple(lines)


__all__ = ['PdfDocumentParser']
