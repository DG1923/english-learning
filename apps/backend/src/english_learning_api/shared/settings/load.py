from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    PydanticBaseSettingsSource,
)

from english_learning_api.shared.settings.settings import Settings
from english_learning_api.shared.settings.ytdlp import SentenceLimits


def api_root() -> Path:
    """Return apps/backend directory."""
    return Path(__file__).resolve().parents[4]


def _read_yaml() -> dict[str, Any]:
    path = api_root() / "config" / "settings.yaml"
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        return {}


def _nonempty(mapping: dict[str, Any]) -> dict[str, Any]:
    """Drop empty values so yaml never shadows env (whole-dict shadowing)."""
    return {k: v for k, v in mapping.items() if v not in (None, "", [])}


class YamlConfigSettingsSource(PydanticBaseSettingsSource):
    """Lowest-priority source: ``config/settings.yaml``.

    Maps the YAML layout onto the flat Settings model (env still wins).
    Only non-empty values are provided, so an unconfigured yaml section
    never shadows environment variables.
    """

    def __init__(self, settings_cls: type[BaseSettings]):
        super().__init__(settings_cls)
        raw = _read_yaml()
        voice = raw.get("voice", {}) or {}
        self._data: dict[str, Any] = {
            "transcript": _nonempty(raw.get("transcript", {}) or {}),
            "llm": _nonempty(
                {
                    "url": (voice.get("llm", {}) or {}).get("base_url", ""),
                    "model": (voice.get("llm", {}) or {}).get("model", ""),
                    "key": (voice.get("llm", {}) or {}).get("api_key", ""),
                }
            ),
            "tts": _nonempty(
                {
                    "url": (voice.get("tts", {}) or {}).get("base_url", ""),
                    "key": (voice.get("tts", {}) or {}).get("api_key", ""),
                    "voice": (voice.get("tts", {}) or {}).get("voice", ""),
                    "model": (voice.get("tts", {}) or {}).get("model", ""),
                }
            ),
            "identity": _nonempty(raw.get("identity", {}) or {}),
            "database_url": (raw.get("database", {}) or {}).get("url", ""),
        }

    def get_field_value(self, field, field_name):  # type: ignore[no-untyped-def]
        value = self._data.get(field_name)
        return value, field_name, value is not None

    def __call__(self) -> dict[str, Any]:  # type: ignore[no-untyped-def]
        # Scalars: skip empties so model defaults apply. Dicts: keep (possibly
        # partial) so nested sub-models fill their own defaults.
        out: dict[str, Any] = {}
        for key, value in self._data.items():
            if isinstance(value, dict):
                out[key] = value
            elif value not in (None, ""):
                out[key] = value
        return out


def _repo_dotenv_files() -> list[str]:
    candidates = (Path.cwd() / ".env", api_root().parent.parent / ".env", api_root() / ".env")
    return [str(c) for c in candidates if c.is_file()]


class SettingsWithYaml(Settings):
    """Settings with ``config/settings.yaml`` as the lowest-priority source.

    Priority: constructor args > environment > ``.env`` > yaml > defaults.
    """

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        dotenv_with_repo_files = DotEnvSettingsSource(
            settings_cls, env_file=_repo_dotenv_files()
        )
        return (
            init_settings,
            env_settings,
            dotenv_with_repo_files,
            YamlConfigSettingsSource(settings_cls),
            file_secret_settings,
        )


def load_settings() -> Settings:
    """Load root settings (fresh read: env > .env file > yaml > defaults)."""
    # Make repo .env files visible as real env vars (python-dotenv preserves
    # case; pydantic's dotenv source lowercases keys, which breaks nested
    # model matching — so .env loading stays here, mapping stays in pydantic).
    try:
        from dotenv import load_dotenv

        for candidate in _repo_dotenv_files():
            load_dotenv(candidate, override=False)
    except ImportError:  # pragma: no cover - dotenv is a hard dep, just in case
        pass
    return SettingsWithYaml()


def transcript_limits() -> tuple[int, int, int]:
    """Return (max_duration_ms, max_chars, max_gap_ms)."""
    t = load_settings().transcript
    return (t.max_duration_ms, t.max_chars, t.max_gap_ms)


def sentence_limits_from_settings() -> SentenceLimits:
    """Build domain SentenceLimits from settings (application edge)."""
    max_duration_ms, max_chars, max_gap_ms = transcript_limits()
    return SentenceLimits(
        max_duration_ms=max_duration_ms,
        max_chars=max_chars,
        max_gap_ms=max_gap_ms,
    )
