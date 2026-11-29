# Courses #97 — extraction spike evidence log (2026-11-29)

All commands were run from repository root `E:\idea\english-learning\courses-ingestion` on Windows. Tools: `uv 0.11.9`, scratch interpreter `CPython 3.13.13`, `git 2.53.0.windows.3`. Scratch venv and generated documents were outside the worktree / inside a `TemporaryDirectory`; both are ephemeral.

## Commands

```powershell
uv venv --python 3.13 "C:\Users\odpai\AppData\Local\Temp\opencode\c1-97-spike-env"
uv pip install --python "C:\Users\odpai\AppData\Local\Temp\opencode\c1-97-spike-env\Scripts\python.exe" -r research/voice-97/courses-c1/spike/requirements.scratch.txt
uv pip freeze --python "C:\Users\odpai\AppData\Local\Temp\opencode\c1-97-spike-env\Scripts\python.exe"
& "C:\Users\odpai\AppData\Local\Temp\opencode\c1-97-spike-env\Scripts\python.exe" research/voice-97/courses-c1/spike/run_extraction_spike.py
uv lock --check
git status --short --untracked-files=all
```

## Install / pinned environment (exact output)

```
Using Python 3.13.13 environment at: C:\Users\odpai\AppData\Local\Temp\opencode\c1-97-spike-env
Resolved 6 packages in 874ms
Downloading lxml (3.9MiB)
 Downloaded lxml
Prepared 4 packages in 812ms
Installed 6 packages in 210ms
 + lxml==6.2.0
 + pillow==13.0.0
 + pypdf==7.2.0
 + python-pptx==1.0.2
 + typing-extensions==4.16.0
 + xlsxwriter==3.3.4
```

`uv pip freeze --python <scratch venv>` (stderr line `Using Python 3.13.13 environment at: …` omitted):

```
lxml==6.2.0
pillow==13.0.0
pypdf==7.2.0
python-pptx==1.0.2
typing-extensions==4.16.0
xlsxwriter==3.3.4
```

## Spike driver output (stdout, verbatim)

```
script=courses-97-real-format-extraction-spike
python=3.13.13
pypdf_version=7.2.0
python_pptx_version=1.0.2
pdf_1_pages=1
pdf_1_bytes=698
pdf_1_header_hits=1
pdf_1_page_order_matches=True
pdf_1_first_page_lines=['COURSE-HEADER::SHADOWING-101', 'PDF-PAGE-001', 'PDF-LINE-001-A', 'PDF-LINE-001-B']
pdf_1_extract_ms_median_of_3=0.76
pdf_1_extract_ms_samples=[0.897, 0.76, 0.693]
pdf_1_first_page_content_stream_bytes=153
pptx_1_slides=1
pptx_1_bytes=28375
pptx_1_header_hits=1
pptx_1_slide_order_matches=True
pptx_1_first_slide_lines=['COURSE-HEADER::SHADOWING-101', 'PPTX-SLIDE-001', 'PPTX-LINE-001-A', 'PPTX-LINE-001-B']
pptx_1_extract_ms_median_of_3=6.185
pptx_1_extract_ms_samples=[4.632, 6.307, 6.185]
pdf_5_pages=5
pdf_5_bytes=2213
pdf_5_header_hits=5
pdf_5_page_order_matches=True
pdf_5_first_page_lines=['COURSE-HEADER::SHADOWING-101', 'PDF-PAGE-001', 'PDF-LINE-001-A', 'PDF-LINE-001-B']
pdf_5_extract_ms_median_of_3=7.3
pdf_5_extract_ms_samples=[7.3, 6.719, 9.618]
pdf_5_first_page_content_stream_bytes=153
pptx_5_slides=5
pptx_5_bytes=32277
pptx_5_header_hits=5
pptx_5_slide_order_matches=True
pptx_5_first_slide_lines=['COURSE-HEADER::SHADOWING-101', 'PPTX-SLIDE-001', 'PPTX-LINE-001-A', 'PPTX-LINE-001-B']
pptx_5_extract_ms_median_of_3=9.872
pptx_5_extract_ms_samples=[7.475, 11.64, 9.872]
pdf_25_pages=25
pdf_25_bytes=9814
pdf_25_header_hits=25
pdf_25_page_order_matches=True
pdf_25_first_page_lines=['COURSE-HEADER::SHADOWING-101', 'PDF-PAGE-001', 'PDF-LINE-001-A', 'PDF-LINE-001-B']
pdf_25_extract_ms_median_of_3=16.523
pdf_25_extract_ms_samples=[16.523, 18.899, 12.442]
pdf_25_first_page_content_stream_bytes=153
pptx_25_slides=25
pptx_25_bytes=51774
pptx_25_header_hits=25
pptx_25_slide_order_matches=True
pptx_25_first_slide_lines=['COURSE-HEADER::SHADOWING-101', 'PPTX-SLIDE-001', 'PPTX-LINE-001-A', 'PPTX-LINE-001-B']
pptx_25_extract_ms_median_of_3=13.918
pptx_25_extract_ms_samples=[13.918, 15.739, 11.772]
empty_pdf_pages=1
empty_pdf_extract_text_repr=''
empty_pdf_content_stream_bytes=25
zero_page_pdf_pages=0
bad_pdf_exception=PdfReadError: startxref not found
pdf_bytes_named_pptx_exception=PackageNotFoundError: Package not found at 'C:\Users\odpai\AppData\Local\Temp\c1-97-spike-m9exj8fn\pdf-bytes-with-pptx-nam
bad_pptx_exception=PackageNotFoundError: Package not found at 'C:\Users\odpai\AppData\Local\Temp\c1-97-spike-m9exj8fn\bad.pptx'
pptx_bytes_named_pdf_exception=PdfStreamError: Stream has ended unexpectedly
scratch_files_removed_on_exit=TemporaryDirectory
```

**stderr observed during the same run** (pypdf diagnostics when handed PPTX bytes under a `.pdf` name; the temp path in the exception strings above is the run-specific `TemporaryDirectory` suffix):

```
invalid pdf header: b'PK\x03\x04\x14'
EOF marker not found
```

## Timing / sample-size summary (no thresholds, no gates)

| Sample | PDF bytes | PDF median of 3 (ms) | PPTX bytes | PPTX median of 3 (ms) |
|---|---:|---:|---:|---:|
| 1 page / slide | 698 | 0.76 | 28,375 | 6.185 |
| 5 pages / slides | 2,213 | 7.3 | 32,277 | 9.872 |
| 25 pages / slides | 9,814 | 16.523 | 51,774 | 13.918 |

Raw three-run samples are in the stdout block above. Single host, small synthetic documents, warm imports; these are observations, not capacity or latency acceptance values.

## Production-untouched checks (exact output)

```
$ uv lock --check
Resolved 134 packages in 56ms

$ git status --short --untracked-files=all
?? research/voice-97/courses-c1/spike/requirements.scratch.txt
?? research/voice-97/courses-c1/spike/run_extraction_spike.py
```

No `apps/`, `uv.lock`, `deploy/`, `.env`, auth, queue, route or DB file appears in the diff. This snapshot was taken before `README.md` and this evidence file were authored; the final commit stages all four explicit paths in this directory.
