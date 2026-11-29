"""PPTX text extraction adapter using the pinned ``python-pptx==1.0.2`` parser.

No OCR, no model call, no file I/O: slide/shape/paragraph order is preserved
from in-memory staged bytes. Library-specific exceptions are translated into
the domain's typed ``ExtractionError``.
"""
from __future__ import annotations

import io

from pptx import Presentation

from english_learning_api.domain.courses import DocumentParser, ExtractionError


class PptxDocumentParser:
    """Extract ordered, non-empty text lines from a digitally-born PPTX."""

    def extract(self, raw: bytes) -> tuple[str, ...]:
        """Return slide-ordered lines; fail closed on an empty text layer.

        Raises:
            ExtractionError: ``invalid_format`` or ``extraction_empty``.
        """
        if not raw.startswith(b'PK\x03\x04'):
            raise ExtractionError('invalid_format')
        try:
            presentation = Presentation(io.BytesIO(raw))
            lines: list[str] = []
            for slide in presentation.slides:
                for shape in slide.shapes:
                    if not shape.has_text_frame:
                        continue
                    for paragraph in shape.text_frame.paragraphs:
                        text = paragraph.text.strip()
                        if text:
                            lines.append(text)
        except Exception as exc:  # library-specific error types vary by version
            raise ExtractionError('invalid_format') from exc
        if not lines:
            raise ExtractionError('extraction_empty')
        return tuple(lines)


__all__ = ['PptxDocumentParser']
