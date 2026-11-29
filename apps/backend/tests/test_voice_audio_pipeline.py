"""Slice 1: real-audio pipeline contract — single Qwen 2.5 0.5B via llama.cpp.

Tier: L0 deterministic unit (never real-device evidence — QA pack §2).
Covers: VOICE-001/002/003/005/006, PLATFORM-003, BASE-03/BASE-04.
L3 device cases (AUD-01/02, INT-01/02/03/09, ECHO-*) stay BLOCKED (no hardware).
"""
from __future__ import annotations


def test_single_fixed_model_allowlist() -> None:
    from english_learning_api.domain.voice.audio_pipeline import (
        ALLOWED_VOICE_MODELS,
        TUTOR_MODEL_ID,
        TUTOR_RUNTIME,
    )

    assert TUTOR_MODEL_ID == "qwen2.5:0.5b"
    assert TUTOR_RUNTIME == "llama.cpp"
    assert ALLOWED_VOICE_MODELS == frozenset({TUTOR_MODEL_ID})


def test_router_allowlist_matches_contract() -> None:
    from english_learning_api.api.routers.v1.voice_router import VOICE_MODELS
    from english_learning_api.domain.voice.audio_pipeline import ALLOWED_VOICE_MODELS

    assert VOICE_MODELS == set(ALLOWED_VOICE_MODELS)


def test_audio_pipeline_options_require_server_audio_input() -> None:
    from english_learning_api.domain.voice.audio_pipeline import build_pipeline_options

    options = build_pipeline_options()
    assert options.audio_input is True
    assert options.vad == "silero"
    assert options.allow_interruptions is True
    assert options.model_switching is False
    assert options.stt in ("openai-compatible", "unconfigured")


def test_stale_epoch_tokens_discarded() -> None:
    from english_learning_api.domain.voice.audio_pipeline import is_stale_epoch

    assert is_stale_epoch(token_epoch=1, current_epoch=2) is True
    assert is_stale_epoch(token_epoch=2, current_epoch=2) is False


def test_out_of_order_stt_partials_commit_once() -> None:
    from english_learning_api.domain.voice.audio_pipeline import SttSequencer

    seq = SttSequencer()
    assert seq.feed(seq_no=3, text="museum", is_final=False) is None
    assert seq.feed(seq_no=1, text="I went", is_final=False) is None
    assert seq.feed(seq_no=2, text="to the", is_final=False) is None
    committed = seq.feed(seq_no=4, text="I went to the museum", is_final=True)
    assert committed == "I went to the museum"
    # Delayed duplicate final from the committed turn must not recommit.
    assert seq.feed(seq_no=4, text="I went to the museum", is_final=True) is None


def test_livekit_agent_uses_shared_contract(monkeypatch) -> None:
    import importlib.util
    from pathlib import Path

    from english_learning_api.domain.voice.audio_pipeline import (
        ALLOWED_VOICE_MODELS,
        TUTOR_SYSTEM_PROMPT,
    )

    spec = importlib.util.spec_from_file_location(
        "livekit_agent_under_test",
        Path(__file__).resolve().parents[1] / "scripts" / "livekit_agent.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.PROMPT == TUTOR_SYSTEM_PROMPT
    assert set(module.MODELS) == set(ALLOWED_VOICE_MODELS)

    gemma = "/models/gemma-4-4b-it-GGUF/gemma-4-E4B-it-Q4_K_M.gguf"
    monkeypatch.setattr(module, "LIVEKIT_MODEL", gemma)
    monkeypatch.setattr(module, "LLM_URL", "http://127.0.0.1:8080/v1")
    monkeypatch.setattr(module.openai, "LLM", lambda **options: options)
    options = module.make_llm()
    assert options["model"] == gemma
    assert options["base_url"] == "http://127.0.0.1:8080/v1"
    assert options["max_completion_tokens"] == 64
    assert options["extra_body"] == {"reasoning_effort": "none", "reasoning_budget": 0}
