# Courses #100 — pinned parser port verification (scratch only)

**Status:** `SCRATCH_ONLY__SYNTHETIC_DOCUMENTS__NO_PRODUCTION_DEP_CHANGE`
**One writer:** this workstream. **Reused evidence:** `research/voice-97/courses-c1/spike/`
(pinned `pypdf==7.2.0`, `python-pptx==1.0.2`, synthetic PDF/PPTX generators and
extraction order observations). The scratch venv created for #97 was reused; all
documents were generated inside a `TemporaryDirectory` and removed on exit.

## Commands (repository root)

```powershell
& "C:\Users\odpai\AppData\Local\Temp\opencode\c1-97-spike-env\Scripts\python.exe" research/voice-100/courses-c1/run_parser_port_spike.py
uv lock --check
git status --short --untracked-files=all
```

## Driver output (verbatim)

```
script=courses-100-pinned-parser-port-spike
pypdf_version=7.2.0
python_pptx_version=1.0.2
port_signature=extract(raw: bytes) -> tuple[str, ...]
pdf_items=['COURSE-HEADER::SHADOWING-101', 'PDF-PAGE-001', 'PDF-LINE-001-A', 'PDF-LINE-001-B']
pdf_order_matches=True
pptx_items=['COURSE-HEADER::SHADOWING-101', 'PPTX-SLIDE-001', 'PPTX-LINE-001-A', 'PPTX-LINE-001-B']
pptx_order_matches=True
empty_pdf=extraction_empty
invalid_bytes=invalid_format
scratch_only=True
production_deps_changed=False
ALL PASS
```

Exit code 0. The adapter implements the same `DocumentParser.extract(raw: bytes)` shape as
the injected production port, dispatches on real PDF/PPTX magic bytes, preserves page and
slide order, and maps an empty text layer and random bytes to the port's typed failures.

## Boundaries / non-claims

- Pins live only in `requirements.scratch.txt` and the throwaway env. `apps/backend/pyproject.toml`
  and `uv.lock` were not edited; production still injects the synthetic marker parser.
- No real user document, upload, route, DB, auth, network call, OCR, deployment or PASS gate.
- Digitally-born synthetic documents only — this is a port-compatibility check, not a
  real-format corpus, OCR proof, latency budget or owner decision O1/O2 approval.
