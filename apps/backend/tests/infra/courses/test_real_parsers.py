"""Pinned real-format adapters on synthetic documents (no OCR, no model call)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'research' / 'voice-97' / 'courses-c1' / 'spike'))

from run_extraction_spike import make_pdf, make_pptx  # noqa: E402

from english_learning_api.domain.courses import ExtractionError  # noqa: E402
from english_learning_api.infra.courses import (  # noqa: E402
    PdfDocumentParser,
    PptxDocumentParser,
    RealDocumentParser,
)

PDF_LINES = ['COURSE-HEADER::SHADOWING-101', 'PDF-PAGE-001', 'LINE-A', 'LINE-B']
PPTX_LINES = ['COURSE-HEADER::SHADOWING-101', 'PPTX-SLIDE-001', 'LINE-A', 'LINE-B']


def test_pdf_parser_preserves_page_order(tmp_path) -> None:
    path = tmp_path / 'lesson.pdf'
    make_pdf(path, [PDF_LINES])
    assert PdfDocumentParser().extract(path.read_bytes()) == tuple(PDF_LINES)


def test_pptx_parser_preserves_slide_order(tmp_path) -> None:
    path = tmp_path / 'lesson.pptx'
    make_pptx(path, [PPTX_LINES])
    assert PptxDocumentParser().extract(path.read_bytes()) == tuple(PPTX_LINES)


def test_magic_dispatch_and_fail_closed(tmp_path) -> None:
    pdf = tmp_path / 'lesson.pdf'
    pptx = tmp_path / 'lesson.pptx'
    empty = tmp_path / 'empty.pdf'
    make_pdf(pdf, [PDF_LINES])
    make_pptx(pptx, [PPTX_LINES])
    make_pdf(empty, [[]])
    parser = RealDocumentParser()
    assert parser.extract(pdf.read_bytes()) == tuple(PDF_LINES)
    assert parser.extract(pptx.read_bytes()) == tuple(PPTX_LINES)
    with pytest.raises(ExtractionError, match='extraction_empty'):
        parser.extract(empty.read_bytes())
    with pytest.raises(ExtractionError, match='invalid_format'):
        parser.extract(b'not a document')
    with pytest.raises(ExtractionError, match='invalid_format'):
        parser.extract(b'PK\x03\x04not-a-real-pptx')
