from pathlib import Path

import english_learning_api.application.application_ytdlp as application_ytdlp


def test_domain_package_does_not_import_share() -> None:
    root = Path(__file__).resolve().parents[1] / "src" / "english_learning_api" / "domain"
    for path in root.rglob("*.py"):
        src = path.read_text(encoding="utf-8")
        assert "english_learning_api.share" not in src, path


def test_application_has_no_gtx_or_download_modules() -> None:
    app = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "english_learning_api"
        / "application"
    )
    names = {p.name for p in app.glob("*.py")}
    assert "translate_gtx.py" not in names
    assert "translate_cache.py" not in names
    assert "ytdlp.py" not in names
    assert "translate.py" not in names


def test_application_ytdlp_source_has_no_recipe_io() -> None:
    source = Path(application_ytdlp.__file__).read_text(encoding="utf-8")
    assert "parse_" not in source
    assert "select_" not in source
    assert "download_subtitle" not in source
    assert "list_subtitle_tracks" not in source
