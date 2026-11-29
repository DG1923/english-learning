"""Synthetic, dependency-free implementation of the ``DocumentParser`` port.

It recognises only explicit ``SYNTH-FIXTURE-*`` byte markers and is **not** a
PDF/PPTX parser. Real-format libraries stay in isolated scratch verification
until an owner decision locks them into the production environment; nothing
here reads a file or imports a third-party format package.
"""
from __future__ import annotations

from english_learning_api.domain.courses import DocumentParser, ExtractionError

PDF_MARKER = 'SYNTH-FIXTURE-PDF'
PPTX_MARKER = 'SYNTH-FIXTURE-PPTX'


class SyntheticDocumentParser:
    """Extract ordered synthetic text slices from labelled in-memory bytes."""

    def extract(self, raw: bytes) -> tuple[str, ...]:
        """Return ordered non-empty text lines after a recognised marker.

        Raises:
            ExtractionError: ``invalid_format`` or ``extraction_empty``.
        """
        lines = raw.decode('utf-8', errors='replace').splitlines()
        marker = lines[0].strip() if lines else ''
        if marker not in (PDF_MARKER, PPTX_MARKER):
            raise ExtractionError('invalid_format')
        items = tuple(line.strip() for line in lines[1:] if line.strip())
        if not items:
            raise ExtractionError('extraction_empty')
        return items


__all__ = ['PDF_MARKER', 'PPTX_MARKER', 'SyntheticDocumentParser']
