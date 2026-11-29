"""Courses #97 — real-format extraction spike on synthetic course documents.

Scratch-only: imports pypdf and python-pptx from a throwaway venv; generates all
inputs in a TemporaryDirectory; touches no production pyproject, route, queue,
auth or DB. No real user files, no arbitrary PASS/FAIL gates: the script prints
observations (counts, order matches, exception types, sizes, timings).

Official API references used:
  pypdf extract-text: https://pypdf.readthedocs.io/en/latest/user/extract-text.html
  python-pptx text:   https://python-pptx.readthedocs.io/en/latest/user/text.html

Run with the scratch env interpreter, e.g.:
  <scratch-venv>/Scripts/python.exe research/voice-97/courses-c1/spike/run_extraction_spike.py
"""
from __future__ import annotations

import statistics
import sys
import tempfile
import time
from pathlib import Path

from pypdf import PdfReader
from pptx import Presentation
from pptx.util import Inches

HEADER = "COURSE-HEADER::SHADOWING-101"


def emit(key: str, value: object) -> None:
    print(f"{key}={value}")


def make_pdf(path: Path, pages: list[list[str]]) -> int:
    """Write a minimal, valid PDF 1.7 with a real text layer (no extra deps)."""
    page_ids: list[int] = []
    stream_ids: list[int] = []
    next_id = 4
    for _ in pages:
        page_ids.append(next_id)
        next_id += 1
        stream_ids.append(next_id)
        next_id += 1

    objects: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: (
            "<< /Type /Pages /Kids ["
            + " ".join(f"{pid} 0 R" for pid in page_ids)
            + f"] /Count {len(pages)} >>"
        ).encode("ascii"),
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    }
    for lines, page_id, stream_id in zip(pages, page_ids, stream_ids):
        ops = ["BT", "/F1 12 Tf", "72 720 Td"]
        for line in lines:
            escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            ops.extend([f"({escaped}) Tj", "0 -16 Td"])
        ops.append("ET")
        stream = "\n".join(ops).encode("latin-1")
        objects[stream_id] = (
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream"
        )
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {stream_id} 0 R >>"
        ).encode("ascii")

    out = bytearray(b"%PDF-1.7\n")
    offsets: dict[int, int] = {}
    for obj_id in sorted(objects):
        offsets[obj_id] = len(out)
        out += f"{obj_id} 0 obj\n".encode("ascii") + objects[obj_id] + b"\nendobj\n"
    xref_at = len(out)
    max_id = max(objects)
    out += f"xref\n0 {max_id + 1}\n".encode("ascii")
    out += b"0000000000 65535 f \n"
    for obj_id in range(1, max_id + 1):
        out += f"{offsets[obj_id]:010d} 00000 n \n".encode("ascii")
    out += (
        f"trailer\n<< /Size {max_id + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_at}\n%%EOF\n"
    ).encode("ascii")
    path.write_bytes(bytes(out))
    return len(out)


def make_pptx(path: Path, slides: list[list[str]]) -> int:
    """Write a real PPTX with one textbox per line using python-pptx."""
    prs = Presentation()
    for lines in slides:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        for row, line in enumerate(lines):
            box = slide.shapes.add_textbox(
                Inches(1), Inches(1 + row * 0.6), Inches(8), Inches(0.5)
            )
            box.text_frame.text = line
    prs.save(str(path))
    return path.stat().st_size


def pdf_lines(page) -> list[str]:
    text = page.extract_text() or ""
    return [line.strip() for line in text.splitlines() if line.strip()]


def pptx_lines(slide) -> list[str]:
    found: list[str] = []
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        for paragraph in shape.text_frame.paragraphs:
            if paragraph.text.strip():
                found.append(paragraph.text.strip())
    return found


def median_ms(fn, reps: int = 3) -> tuple[float, list[float]]:
    samples: list[float] = []
    for _ in range(reps):
        started = time.perf_counter()
        fn()
        samples.append(round((time.perf_counter() - started) * 1000, 3))
    return round(statistics.median(samples), 3), samples


def main() -> int:
    emit("script", "courses-97-real-format-extraction-spike")
    emit("python", sys.version.split()[0])
    import pypdf
    import pptx

    emit("pypdf_version", pypdf.__version__)
    emit("python_pptx_version", pptx.__version__)

    with tempfile.TemporaryDirectory(prefix="c1-97-spike-") as tmp:
        root = Path(tmp)

        # --- sample sizes: pages/slides = 1, 5, 25 ---------------------------
        for size in (1, 5, 25):
            pdf_pages = [
                [HEADER, f"PDF-PAGE-{i:03d}", f"PDF-LINE-{i:03d}-A", f"PDF-LINE-{i:03d}-B"]
                for i in range(1, size + 1)
            ]
            pdf_path = root / f"course-{size}.pdf"
            pdf_bytes = make_pdf(pdf_path, pdf_pages)

            reader = PdfReader(str(pdf_path))
            extracted = [pdf_lines(page) for page in reader.pages]
            flat = [line for page in extracted for line in page]
            page_markers = [line for line in flat if line.startswith("PDF-PAGE-")]
            header_hits = sum(line == HEADER for line in flat)
            expected_order = [f"PDF-PAGE-{i:03d}" for i in range(1, size + 1)]
            emit(f"pdf_{size}_pages", len(reader.pages))
            emit(f"pdf_{size}_bytes", pdf_bytes)
            emit(f"pdf_{size}_header_hits", header_hits)
            emit(f"pdf_{size}_page_order_matches", page_markers == expected_order)
            emit(f"pdf_{size}_first_page_lines", extracted[0])

            def read_pdf() -> None:
                r = PdfReader(str(pdf_path))
                for page in r.pages:
                    page.extract_text()

            med, raw = median_ms(read_pdf)
            emit(f"pdf_{size}_extract_ms_median_of_3", med)
            emit(f"pdf_{size}_extract_ms_samples", raw)
            emit(
                f"pdf_{size}_first_page_content_stream_bytes",
                len(reader.pages[0].get_contents().get_data()),
            )

            pptx_slides = [
                [HEADER, f"PPTX-SLIDE-{i:03d}", f"PPTX-LINE-{i:03d}-A", f"PPTX-LINE-{i:03d}-B"]
                for i in range(1, size + 1)
            ]
            pptx_path = root / f"course-{size}.pptx"
            pptx_bytes = make_pptx(pptx_path, pptx_slides)
            prs = Presentation(str(pptx_path))
            extracted_slides = [pptx_lines(slide) for slide in prs.slides]
            flat_s = [line for slide in extracted_slides for line in slide]
            slide_markers = [line for line in flat_s if line.startswith("PPTX-SLIDE-")]
            header_hits_s = sum(line == HEADER for line in flat_s)
            expected_order_s = [f"PPTX-SLIDE-{i:03d}" for i in range(1, size + 1)]
            emit(f"pptx_{size}_slides", len(prs.slides))
            emit(f"pptx_{size}_bytes", pptx_bytes)
            emit(f"pptx_{size}_header_hits", header_hits_s)
            emit(f"pptx_{size}_slide_order_matches", slide_markers == expected_order_s)
            emit(f"pptx_{size}_first_slide_lines", extracted_slides[0])

            def read_pptx() -> None:
                p = Presentation(str(pptx_path))
                for slide in p.slides:
                    for shape in slide.shapes:
                        if shape.has_text_frame:
                            shape.text_frame.text

            med_s, raw_s = median_ms(read_pptx)
            emit(f"pptx_{size}_extract_ms_median_of_3", med_s)
            emit(f"pptx_{size}_extract_ms_samples", raw_s)

        # --- empty text layer (scan surrogate; no image, no OCR) ------------
        blank_path = root / "empty-text-layer.pdf"
        make_pdf(blank_path, [[]])
        blank_reader = PdfReader(str(blank_path))
        blank_text = blank_reader.pages[0].extract_text()
        emit("empty_pdf_pages", len(blank_reader.pages))
        emit("empty_pdf_extract_text_repr", repr(blank_text))
        emit(
            "empty_pdf_content_stream_bytes",
            len(blank_reader.pages[0].get_contents().get_data()),
        )

        # zero-page PDF
        zero_path = root / "zero-pages.pdf"
        make_pdf(zero_path, [])
        emit("zero_page_pdf_pages", len(PdfReader(str(zero_path)).pages))

        # --- malformed type / wrong extension -------------------------------
        def force_pdf(path: Path) -> int:
            return len(PdfReader(str(path)).pages)  # force deferred parsing

        def force_pptx(path: Path) -> int:
            return len(Presentation(str(path)).slides)

        bad_pdf = root / "bad.pdf"
        bad_pdf.write_bytes(b"%PDF-1.7\nnot really a pdf\n%%EOF\n")
        pdf_as_pptx = root / "pdf-bytes-with-pptx-name.pptx"
        pdf_as_pptx.write_bytes(pdf_path.read_bytes())
        for label, factory, path in (
            ("bad_pdf", force_pdf, bad_pdf),
            ("pdf_bytes_named_pptx", force_pptx, pdf_as_pptx),
        ):
            try:
                factory(path)
                emit(f"{label}_exception", "none")
            except Exception as exc:  # record observed type, no gate
                emit(f"{label}_exception", f"{type(exc).__name__}: {str(exc)[:100]}")

        bad_pptx = root / "bad.pptx"
        bad_pptx.write_bytes(b"not a zip archive")
        pptx_as_pdf = root / "pptx-bytes-with-pdf-name.pdf"
        pptx_as_pdf.write_bytes(pptx_path.read_bytes())
        for label, factory, path in (
            ("bad_pptx", force_pptx, bad_pptx),
            ("pptx_bytes_named_pdf", force_pdf, pptx_as_pdf),
        ):
            try:
                factory(path)
                emit(f"{label}_exception", "none")
            except Exception as exc:
                emit(f"{label}_exception", f"{type(exc).__name__}: {str(exc)[:100]}")

        emit("scratch_files_removed_on_exit", "TemporaryDirectory")
    return 0


if __name__ == "__main__":
    sys.exit(main())
