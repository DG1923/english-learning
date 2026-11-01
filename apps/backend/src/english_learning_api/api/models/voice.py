from __future__ import annotations

from typing import Any

"""Wire policy for the voice WebSocket (LLD §7.2.2).

Single source of truth for the ``session_ready`` frame. The router imports
from here — never from ``domain`` (guarded by ``test_routers_*``).
"""

PROTOCOL_VERSION = 1
POLICY_VERSION = 1
SESSION_POLICY: dict[str, Any] = {
    "silence_normal_ms": 700,
    "silence_hesitation_ms": 1400,
    "connector_words": [
        "and", "but", "so", "because", "or", "if", "when", "while",
        "although", "though", "then", "also", "plus", "since", "unless",
        "until", "however", "therefore", "moreover", "furthermore", "yet",
        "nor", "either", "neither", "both", "well", "like", "um", "uh", "er",
        "ah", "hmm", "think", "mean", "guess", "actually",
    ],
    "continuation_words": [
        "the", "a", "an", "my", "your", "his", "her", "our", "their", "its",
        "of", "to", "in", "on", "at", "for", "with", "from", "about", "into",
        "onto", "that", "which", "who", "what", "where", "when", "how", "why",
    ],
    "filler_words": ["um", "uh", "er", "ah", "hmm", "mm", "mhm"],
    "min_barge_in_words": 2,
    "max_reply_sentences": 2,
    "max_reply_words": 35,
}


def build_session_ready(session_id: str) -> dict[str, Any]:
    """Build the first WS frame after accept (LLD §7.2.2)."""
    return {
        "type": "session_ready",
        "session_id": session_id,
        "protocol_version": PROTOCOL_VERSION,
        "policy_version": POLICY_VERSION,
        "policy": dict(SESSION_POLICY),
    }


__all__ = [
    "POLICY_VERSION",
    "PROTOCOL_VERSION",
    "SESSION_POLICY",
    "build_session_ready",
]
