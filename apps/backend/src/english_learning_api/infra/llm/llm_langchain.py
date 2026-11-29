from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage


class LangChainLlm:
    """OpenAI-compatible chat completion via LangChain (single LLM seam).

    Replaces the hand-rolled httpx client: retries, timeouts and SSE parsing
    are the provider SDK's job. Same ``complete()`` contract as before:

    - ``max_tokens`` caps every reply (FR-09.1: keep replies short).
    - Only ``message.content`` is ever returned — ``reasoning`` fields are
      ignored so the voice never speaks the model's thinking aloud.
    - Empty content raises (the caller maps it to ``AI_EMPTY`` / FR-09.2).
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        *,
        max_tokens: int = 80,
        timeout: float = 60.0,
        temperature: float = 0.7,
        chat_model: Any | None = None,
    ) -> None:
        if chat_model is None:
            from langchain_openai import ChatOpenAI

            normalized = base_url.rstrip("/")
            if not normalized.endswith("/v1"):
                normalized += "/v1"
            chat_model = ChatOpenAI(
                base_url=normalized,
                api_key=api_key or "not-needed",
                model=model,
                max_tokens=max_tokens,
                timeout=timeout,
                temperature=temperature,
                max_retries=2,  # one retry, same as the old adapter
            )
        self._chat_model = chat_model

    def complete(self, prompt: str, system: str | None = None, *, model: str | None = None, history: list[tuple[str, str]] | None = None) -> str:
        messages: list = []
        if system is not None:
            messages.append(SystemMessage(content=system))
        for user, assistant in history or []:
            messages.extend([HumanMessage(content=user), AIMessage(content=assistant)])
        messages.append(HumanMessage(content=prompt))
        try:
            chat = self._chat_model.bind(model=model) if model else self._chat_model
            response = chat.invoke(messages)
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if isinstance(status, int):
                raise RuntimeError(f"LLM HTTP {status}") from exc
            raise RuntimeError(f"LLM request failed: {exc}") from exc
        content = self._extract_text(response)
        if content is None:
            raise RuntimeError("LLM returned invalid response")
        if not content.strip():
            raise RuntimeError("LLM returned empty response")
        return content

    @staticmethod
    def _extract_text(response: Any) -> str | None:
        content = getattr(response, "content", None)
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = [
                block.get("text", "")
                for block in content
                if isinstance(block, dict) and isinstance(block.get("text"), str)
            ]
            text = "".join(parts)
            return text if text else None
        return None
