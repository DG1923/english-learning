"""Courses adapters. Production formats are opt-in; no OCR or model call."""
from __future__ import annotations

from .pdf_parser import PdfDocumentParser
from .pptx_parser import PptxDocumentParser
from .real_document_parser import RealDocumentParser
from .synthetic_parser import SyntheticDocumentParser

__all__ = [
    'PdfDocumentParser',
    'PptxDocumentParser',
    'RealDocumentParser',
    'SyntheticDocumentParser',
]
