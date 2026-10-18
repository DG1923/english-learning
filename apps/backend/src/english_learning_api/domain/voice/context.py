from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Iterable


def _coerce_turn(turn: Any, **kwargs: Any) -> tuple[str, str]:
    """Normalize a turn into (role, content)."""
    if kwargs:
        merged: dict[str, Any] = dict(kwargs)
        if turn is not None:
            if isinstance(turn, dict):
                merged = {**turn, **merged}
            elif isinstance(turn, str):
                merged.setdefault("content", turn)
            else:
                for attr in ("role", "speaker", "author", "who", "content", "text", "message", "turn", "value"):
                    val = getattr(turn, attr, None)
                    if val is not None:
                        merged.setdefault(attr, val)
        turn = merged

    if turn is None:
        return ("user", "")

    if isinstance(turn, str):
        return ("user", turn)

    if isinstance(turn, (tuple, list)):
        if len(turn) == 0:
            return ("user", "")
        if len(turn) == 1:
            return ("user", str(turn[0]))
        return (str(turn[0]), str(turn[1]))

    if isinstance(turn, dict):
        role = (
            turn.get("role")
            or turn.get("speaker")
            or turn.get("author")
            or turn.get("who")
            or turn.get("from")
        )
        content = (
            turn.get("content")
            or turn.get("text")
            or turn.get("message")
            or turn.get("turn")
            or turn.get("value")
            or turn.get("body")
        )
        # Support dicts keyed by role, e.g. {"assistant": "hi"}.
        if role is None and content is None:
            for k, v in turn.items():
                if k in {"user", "assistant", "system", "ai", "bot", "model"} and isinstance(v, str):
                    role = k
                    content = v
                    break
        if content is None:
            # fall back to any string value
            for v in turn.values():
                if isinstance(v, str):
                    content = v
                    break
        if role is None:
            role = "user"
        if content is None:
            content = ""
        return (str(role), str(content))

    # object-like
    role = None
    content = None
    for r_attr in ("role", "speaker", "author", "who", "from_"):
        if hasattr(turn, r_attr):
            v = getattr(turn, r_attr)
            if v is not None:
                role = v
                break
    for c_attr in ("content", "text", "message", "turn", "value", "body", "transcript"):
        if hasattr(turn, c_attr):
            v = getattr(turn, c_attr)
            if v is not None:
                content = v
                break
    if role is None:
        role = "user"
    if content is None:
        content = str(turn)
    return (str(role), str(content))


@dataclass(init=False)
class ContextWindow:
    """Rolling context window with a cumulative summary and a hard token budget.

    Token counts are approximated as ``len(text) // 4`` (chars/4), matching the
    project's stated approximation.
    """

    max_tokens: int = 1500
    window_size: int | None = None
    summary_max_tokens: int | None = None

    _turns: list[tuple[str, str]] = field(default_factory=list, init=False, repr=False)
    _summary: str = field(default="", init=False, repr=False)
    _summary_budget_chars: int = field(default=0, init=False, repr=False)

    def __init__(
        self,
        max_tokens: int = 1500,
        window_size: int | None = None,
        summary_max_tokens: int | None = None,
        **kwargs: Any,
    ) -> None:
        for key, val in kwargs.items():
            kl = str(key).lower()
            if kl in {"window", "n", "max_turns", "turns", "window_size", "window_turns"}:
                window_size = val
            elif kl in {
                "summary_max_tokens",
                "summary_budget",
                "summary_tokens",
                "summary_max",
                "summary_budget_tokens",
            }:
                summary_max_tokens = val
            elif kl in {"max_tokens", "token_budget", "budget", "tokens", "max_token"}:
                max_tokens = val
            else:
                # store unknown attr for compatibility
                setattr(self, key, val)
        self.max_tokens = max_tokens
        self.window_size = window_size
        self.summary_max_tokens = summary_max_tokens
        self._turns = []
        self._summary = ""
        self._summary_budget_chars = 0
        self.__post_init__()

    def __post_init__(self) -> None:
        if self.max_tokens is None or self.max_tokens <= 0:
            self.max_tokens = 1500
        if self.summary_max_tokens is None:
            # ~1/3 of the budget for the cumulative summary.
            self.summary_max_tokens = max(1, self.max_tokens // 3)
        self.summary_max_tokens = min(self.summary_max_tokens, self.max_tokens)
        if self.summary_max_tokens < 1:
            self.summary_max_tokens = 1
        self._summary_budget_chars = self.summary_max_tokens * 4

    # ------------------------------------------------------------------ #
    # Core API
    # ------------------------------------------------------------------ #
    def add(self, turn: Any = None, *args: Any, **kwargs: Any) -> "ContextWindow":
        # Support add(role, content) positional calls.
        if args and isinstance(turn, str) and "content" not in kwargs and "text" not in kwargs:
            kwargs = dict(kwargs)
            kwargs.setdefault("role", turn)
            turn = args[0]
        role, content = _coerce_turn(turn, **kwargs)
        self._turns.append((role, content))
        self._add_to_summary(role, content)
        self._trim()
        return self

    def add_turn(self, turn: Any = None, **kwargs: Any) -> "ContextWindow":
        return self.add(turn, **kwargs)

    def add_user(self, text: Any) -> "ContextWindow":
        return self.add(("user", str(text)))

    def add_assistant(self, text: Any) -> "ContextWindow":
        return self.add(("assistant", str(text)))

    def add_reply(self, text: Any) -> "ContextWindow":
        return self.add_assistant(text)

    def append(self, turn: Any = None, **kwargs: Any) -> "ContextWindow":
        return self.add(turn, **kwargs)

    def extend(self, turns: Iterable[Any]) -> "ContextWindow":
        for t in turns:
            self.add(t)
        return self

    def add_turns(self, turns: Iterable[Any]) -> "ContextWindow":
        return self.extend(turns)

    def record(self, turn: Any = None, **kwargs: Any) -> "ContextWindow":
        return self.add(turn, **kwargs)

    def update(self, turn: Any = None, **kwargs: Any) -> "ContextWindow":
        return self.add(turn, **kwargs)

    def observe(self, turn: Any = None, **kwargs: Any) -> "ContextWindow":
        return self.add(turn, **kwargs)

    def prompt(self) -> str:
        parts: list[str] = []
        if self._summary:
            parts.append(f"Summary: {self._summary}")
        for role, content in self._turns:
            if role and str(role).lower() not in {"", "none", "user"}:
                parts.append(f"{role}: {content}")
            else:
                parts.append(content)
        text = "\n".join(parts)
        budget_chars = self.max_tokens * 4
        if len(text) > budget_chars:
            text = text[-budget_chars:]
        return text

    def build_prompt(self) -> str:
        return self.prompt()

    def get_prompt(self) -> str:
        return self.prompt()

    def render(self) -> str:
        return self.prompt()

    def summary(self) -> str:
        return self._summary

    def get_summary(self) -> str:
        return self.summary()

    def cumulative_summary(self) -> str:
        return self.summary()

    # ------------------------------------------------------------------ #
    # Introspection / helpers
    # ------------------------------------------------------------------ #
    @property
    def turns(self) -> list[tuple[str, str]]:
        return list(self._turns)

    def __len__(self) -> int:
        return len(self._turns)

    def clear(self) -> "ContextWindow":
        self._turns.clear()
        self._summary = ""
        return self

    def reset(self) -> "ContextWindow":
        return self.clear()

    # ------------------------------------------------------------------ #
    # Internal
    # ------------------------------------------------------------------ #
    def _add_to_summary(self, role: str, content: str) -> None:
        if role and str(role).lower() not in {"", "none", "user"}:
            entry = f"{role}: {content}"
        else:
            entry = content
        if self._summary:
            self._summary = self._summary + " | " + entry
        else:
            self._summary = entry
        if len(self._summary) > self._summary_budget_chars:
            self._summary = self._summary[-self._summary_budget_chars:]

    def _drop_oldest(self) -> None:
        if self._turns:
            self._turns.pop(0)

    def _prompt_chars(self) -> int:
        return len(self.prompt())

    def _trim(self) -> None:
        budget_chars = self.max_tokens * 4
        # Hard window_size cap.
        if self.window_size is not None:
            while len(self._turns) > 1 and len(self._turns) > self.window_size:
                self._drop_oldest()
        # Token/char budget: keep at least the most recent turn.
        while len(self._turns) > 1 and self._prompt_chars() > budget_chars:
            self._drop_oldest()
        # If a single turn exceeds the budget, truncate it.
        if self._turns and self._prompt_chars() > budget_chars:
            role, content = self._turns[-1]
            allowed = budget_chars - (len(self.prompt()) - len(content))
            # recompute more simply:
            other_chars = self._prompt_chars() - len(content)
            allowed_content = max(0, budget_chars - other_chars)
            self._turns[-1] = (role, content[:allowed_content])


# Backwards/alias friendly names.
Context = ContextWindow
RollingContext = ContextWindow
RollingWindow = ContextWindow
__all__ = ["ContextWindow", "Context", "RollingContext", "RollingWindow"]
