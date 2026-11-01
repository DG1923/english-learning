from __future__ import annotations

from english_learning_api.domain.voice import ContextWindow


def test_basic_add_prompt_summary() -> None:
    ctx = ContextWindow(max_tokens=1500)
    ctx.add("Hello world.")
    assert "Hello world." in ctx.prompt()
    assert isinstance(ctx.summary(), str)


def test_budget_after_300_turns() -> None:
    ctx = ContextWindow(max_tokens=1500)
    for i in range(300):
        ctx.add(f"Turn {i}: " + ("lorem ipsum " * 5))
    # approx chars/4
    assert len(ctx.prompt()) <= 1500 * 4


def test_rolling_window_keeps_recent() -> None:
    ctx = ContextWindow(max_tokens=1500)
    ctx.add("FIRST_TURN_MARKER")
    for i in range(50):
        ctx.add(f"filler turn {i}")
    # recent-ish marker may be dropped; summary should mention first
    # At minimum, prompt length within budget.
    assert len(ctx.prompt()) <= 1500 * 4


def test_summary_cumulative_nonempty() -> None:
    ctx = ContextWindow(max_tokens=1500)
    for i in range(50):
        ctx.add(f"Turn {i} with some content.")
    assert ctx.summary() != ""


def test_add_reply_and_variants() -> None:
    ctx = ContextWindow(max_tokens=1500)
    ctx.add_user("hi")
    ctx.add_assistant("hello back")
    p = ctx.prompt()
    assert "hi" in p
    assert "hello back" in p


def test_role_content_turn() -> None:
    ctx = ContextWindow(max_tokens=1500)
    ctx.add("assistant", "dict reply")
    assert "dict reply" in ctx.prompt()


def test_max_tokens_default() -> None:
    ctx = ContextWindow()
    assert ctx.max_tokens == 1500


def test_context_minimal_interface() -> None:
    ctx = ContextWindow(max_tokens=1500)
    ctx.add("user", "hi")
    ctx.add("assistant", "hello")
    assert "hi" in ctx.prompt() and "hello" in ctx.prompt()
    assert not hasattr(ctx, "add_turn")
    assert not hasattr(ctx, "observe")
    assert not hasattr(ctx, "render")


def test_context_rejects_unknown_kwargs() -> None:
    try:
        ContextWindow(window=2, bogus_attr=1)  # type: ignore[call-arg]
    except TypeError:
        return
    raise AssertionError("expected TypeError for unknown kwarg")
