# Project conventions

User-owned. The agent may **propose** a change; it writes this file only after you approve the exact edit.

Must / must-not for **this** repo (not gsuper plugin rules).

---

## Backend layers (`apps/backend`)

Locked **EL-8-clean-layers** (supersedes EL-7 “adapters at application edge”).

```text
api  →  application  →  domain
                            ↑
                         share   (adapters implement Protocol)
```

- **api** — HTTP only: validate + map error. Calls `Application*` from the composition root. No `domain.*`, no `share.db`.
- **application** — orchestrator only: open session, `new` share adapters, construct `Service*(ports)`, call **one** use-case. Owns **sentence** cache policy (hit with some `vi` → return; miss or EN-only → fetch → save). Does not parse VTT or call Google HTTP.
- **domain** — `Service*` + Protocol + recipe / translate logic. No `share`, FastAPI, SQLAlchemy, or gtx `requests`.
- **share** — infra: engine/session, `crud/`, GTX HTTP, yt-dlp download. Implements Protocol. May import leaf `domain.transcript`. Must not import `Service*` / `application`.
- **settings** — YAML/env loaders at the edge; Application passes defaults or YAML once.

### Two domains + two application façades

| Domain | Application | Responsibility |
|--------|-------------|----------------|
| `domain/ytdlp/service_ytdlp` (`ServiceYtdlp`) | `application/application_ytdlp` (`ApplicationYtdlp`) | YouTube captions → timed EN (+ VI if YouTube has it) |
| `domain/translate/service_translate` (`ServiceTranslate`) | `application/application_translate` (`ApplicationTranslate`) | EN→VI + text cache port; optional persist `sentence.vi` |

### File & class shape

- One public class per `.py` in `application/` and `domain/` (leaf types in `transcript.py` / `youtube_id.py` stay dataclasses / regex).
- Domain entry: `service_<name>.py` → `Service<Name>`.
- Application entry: `application_<name>.py` → `Application<Name>`.
- Adapters live in **`share/`**, one class per file (`translate_gtx.py`, `crud/translations.py`, `ytdlp_download.py`) — not `application_*` / `service_*`.
- Private `_parse.py` / `_select.py`: pure functions OK until a later rename.

```text
api/
  main.py                      # composition root: session_factory → Application*
  routers/                     # validate + map error only

application/
  application_ytdlp.py         # class ApplicationYtdlp
  application_translate.py     # class ApplicationTranslate

domain/
  transcript.py                # leaf types
  youtube_id.py                # YOUTUBE_ID_RE
  ytdlp/
    service_ytdlp.py
    ports.py                   # CaptionFetcher
    _parse.py / _select.py / settings.py
  translate/
    service_translate.py
    ports.py                   # Translator, TranslationCache

share/
  db.py                        # engine / session / init_schema only
  models.py
  crud/
    sentences.py
    translations.py
  translate_gtx.py
  ytdlp_download.py
```

```python
# application — wire only
@dataclass
class ApplicationTranslate:
    session_factory: Callable[[], Session]

    def translate(self, text: str, ...) -> str:
        with self.session_factory() as session:
            return ServiceTranslate(
                translator=GtxTranslator(),
                cache=SqlAlchemyTranslationCache(session),
            ).translate_en_to_vi(text)
```

### Import direction (must)

| From → To | Allowed? |
|-----------|----------|
| `api` → `application` | Yes |
| `api` → `domain` / `share` | **No** |
| `application` → `Service*` + leaf + settings + `share` (to **new** adapters) | Yes |
| `application` → domain internals (`_parse`, `_select`, `_download`) | **No** |
| `domain/ytdlp` ↔ `domain/translate` | **No** |
| `domain` → leaf `transcript` / `youtube_id` | Yes |
| `domain` → `share` / `application` / `api` / SQLAlchemy | **No** |
| `share` → leaf `transcript` | Yes |
| `share` → `Service*` / `application` | **No** |

### Must / must-not

**Must**

- Exactly these two product domains until a new capability is locked.
- `Service*` / `Application*` as the public entries; one class per file.
- Sentence cache policy in Application; text-translation cache via Protocol on `ServiceTranslate`.
- IO (GTX, SQL, yt-dlp subprocess) in `share`, injected at Application.
- `main.py` constructs Application with `session_factory`.

**Must not**

- `translate_gtx.py` / translation SQL adapter / yt-dlp download inside `application/` or `domain/`.
- Domain import `share`.
- Application that composes parse/select/download.
- Mini-domains that force Application to reassemble the caption pipeline.
- Layer `lib/` or rename `share/` → `infrastructure/` without a new lock.
- God-module functions as the long-term public façade.

### Aligned (EL-8)

Target above. Code may still use `application/ytdlp.py` functions and adapters in `application/` until this ticket’s plan is implemented. EL-7 “do not pass cache into domain” applies to **sentence** cache only — not the translation `TranslationCache` port.

---

## Lock VOICE-1 (2026-10-17) — voice agent domains, shared AI ports, shared CRUD lib

Mở đúng những giới hạn được nêu tên dưới đây; phần còn lại của EL-8 giữ nguyên.

- Domain sản phẩm thành **bốn**: `ytdlp`, `translate`, `voice`, `xray`.
  - `domain/voice/service_voice.py` → `ServiceVoice` (Feature 1–3)
  - `domain/xray/service_xray.py` → `ServiceXray` (Feature 4–5)
- **Leaf mới `domain/ai_ports.py`**: chỉ Protocol + dataclass, không IO, được mọi domain
  import y như `domain.transcript` hiện nay. Chứa `SpeechToText`, `TextToSpeech`,
  `LanguageModel`, `ConversationMemory`, `WordTiming`, `PronunciationAssessment`.
  Import rule: `domain/* → domain/ai_ports` **Yes** (leaf); `domain/ai_ports → bất kỳ` **No**.
- Adapter của các Protocol đó nằm ở **`share/`**, một class một file, wire ở Application.
- **`libs/db`** (mới, top-level, Python-only, thành viên mới của uv workspace) — base/model/CRUD
  dùng chung cho nhiều hơn một backend. `apps/backend` phụ thuộc nó; `share/` được import nó.
  `libs/db` **không** được import `domain` / `application` / `api`.
- Vẫn **must not**: thêm layer tên `lib/` **bên trong** `apps/backend`; đổi tên `share/`.
  `libs/` là workspace member, không phải một backend layer.
