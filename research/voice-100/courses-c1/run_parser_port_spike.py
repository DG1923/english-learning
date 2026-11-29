"""Courses #100 — pinned parser deps verified against the injected port shape.

Scratch only. Imports pypdf/python-pptx from the throwaway #97 env and reuses
that spike's synthetic document generators. It proves that a real-format
adapter can satisfy ``DocumentParser.extract(raw: bytes) -> tuple[str, ...]``
on synthetic digitally-born documents without touching production deps,
routes, DB, auth, real user files or the network. No PASS gate is claimed.

Run with the isolated scratch interpreter:
  <scratch-venv>/Scripts/python.exe research/voice-100/courses-c1/run_parser_port_spike.py
"""
from __future__ import annotations

import io
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'research' / 'voice-97' / 'courses-c1' / 'spike'))

from pypdf import PdfReader  # noqa: E402 - scratch-only dependency
from pptx import Presentation  # noqa: E402 - scratch-only dependency
from run_extraction_spike import (  # noqa: E402 - reuses #97 generator evidence
    HEADER,
    make_pdf,
    make_pptx,
    pdf_lines,
    pptx_lines,
)

PDF_LINES = [HEADER, 'PDF-PAGE-001', 'PDF-LINE-001-A', 'PDF-LINE-001-B']
PPTX_LINES = [HEADER, 'PPTX-SLIDE-001', 'PPTX-LINE-001-A', 'PPTX-LINE-001-B']


class PinnedDocumentParser:
    """Scratch adapter matching the production ``DocumentParser`` port."""

    def extract(self, raw: bytes) -> tuple[str, ...]:
        if raw.startswith(b'%PDF-'):
            reader = PdfReader(io.BytesIO(raw))
            items = [line for page in reader.pages for line in pdf_lines(page)]
        elif raw[:2] == b'PK':
            presentation = Presentation(io.BytesIO(raw))
            items = [
                line
                for slide in presentation.slides
                for line in pptx_lines(slide)
            ]
        else:
            raise ValueError('invalid_format')
        if not items:
            raise ValueError('extraction_empty')
        return tuple(items)


def emit(key: str, value: object) -> None:
    print(f'{key}={value}')


def main() -> int:
    parser = PinnedDocumentParser()
    with tempfile.TemporaryDirectory(prefix='c1-100-parser-port-') as tmp:
        root = Path(tmp)
        pdf_path = root / 'lesson.pdf'
        pptx_path = root / 'lesson.pptx'
        empty_path = root / 'empty.pdf'
        make_pdf(pdf_path, [PDF_LINES])
        make_pptx(pptx_path, [PPTX_LINES])
        make_pdf(empty_path, [[]])

        pdf_items = parser.extract(pdf_path.read_bytes())
        pptx_items = parser.extract(pptx_path.read_bytes())
        pdf_ok = list(pdf_items) == PDF_LINES
        pptx_ok = list(pptx_items) == PPTX_LINES
        try:
            parser.extract(empty_path.read_bytes())
            empty_result = 'unexpected_success'
        except ValueError as exc:
            empty_result = str(exc)
        try:
            parser.extract(b'not a document')
            invalid_result = 'unexpected_success'
        except ValueError as exc:
            invalid_result = str(exc)

    emit('script', 'courses-100-pinned-parser-port-spike')
    emit('pypdf_version', version('pypdf'))
    emit('python_pptx_version', version('python-pptx'))
    emit('port_signature', 'extract(raw: bytes) -> tuple[str, ...]')
    emit('pdf_items', list(pdf_items))
    emit('pdf_order_matches', pdf_ok)
    emit('pptx_items', list(pptx_items))
    emit('pptx_order_matches', pptx_ok)
    emit('empty_pdf', empty_result)
    emit('invalid_bytes', invalid_result)
    emit('scratch_only', True)
    emit('production_deps_changed', False)
    ok = (
        pdf_ok
        and pptx_ok
        and empty_result == 'extraction_empty'
        and invalid_result == 'invalid_format'
    )
    print('ALL', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
