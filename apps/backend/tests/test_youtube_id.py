from pathlib import Path

from english_learning_api.application import application_translate as translate_mod
from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE


def test_translate_module_does_not_import_domain_ytdlp() -> None:
    src = Path(translate_mod.__file__).read_text(encoding="utf-8")
    assert "domain.ytdlp" not in src
    assert YOUTUBE_ID_RE.match("dQw4w9WgXcQ")
    assert not YOUTUBE_ID_RE.match("nope")
