from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(init=False)
class ContextWindow:
    """Rolling context window with a cumulative summary and a hard token budget.

    Token counts are approximated as ``len(text) // 4`` (chars/4), matching the
    project's stated approximation.

    The interface is deliberately small: ``add`` / ``add_user`` /
    ``add_assistant`` to record turns, ``prompt`` to render, ``summary`` to
    inspect the cumulative summary, ``clear`` to reset.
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
    ) -> None:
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
    def add(self, role: str = "user", content: str = "") -> "ContextWindow":
        """Record one turn.

        Args:
            role: ``"user"`` or ``"assistant"`` (stored verbatim otherwise).
            content: The turn text. A single positional argument is treated
                as user content: ``add("hello")`` == ``add("user", "hello")``.
        """
        if content == "" and role not in ("user", "assistant", "system"):
            role, content = "user", role
        self._turns.append((str(role), str(content)))
        self._add_to_summary(str(role), str(content))
        self._trim()
        return self

    def add_user(self, text: str) -> "ContextWindow":
        return self.add("user", str(text))

    def add_assistant(self, text: str) -> "ContextWindow":
        return self.add("assistant", str(text))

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

    def summary(self) -> str:
        return self._summary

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
            # recompute more simply:
            other_chars = self._prompt_chars() - len(content)
            allowed_content = max(0, budget_chars - other_chars)
            self._turns[-1] = (role, content[:allowed_content])


__all__ = ["ContextWindow"]
