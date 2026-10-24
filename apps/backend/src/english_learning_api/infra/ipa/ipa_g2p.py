"""Text-to-IPA (G2P) share adapter.

Converts text to IPA. Prefers the ``g2p-en`` Python package when it is
available, otherwise shells out to ``espeak-ng``. Never raises: any failure
(including missing backends) yields ``""``.
"""

from __future__ import annotations

import shutil
import subprocess
from typing import Sequence

_ARPABET_TO_IPA: dict[str, str] = {
    "AA": "ɑ",
    "AE": "æ",
    "AH": "ə",
    "AO": "ɔ",
    "AW": "aʊ",
    "AY": "aɪ",
    "B": "b",
    "CH": "tʃ",
    "D": "d",
    "DH": "ð",
    "EH": "ɛ",
    "ER": "ɜr",
    "EY": "eɪ",
    "F": "f",
    "G": "ɡ",
    "HH": "h",
    "IH": "ɪ",
    "IY": "i",
    "JH": "dʒ",
    "K": "k",
    "L": "l",
    "M": "m",
    "N": "n",
    "NG": "ŋ",
    "OW": "oʊ",
    "OY": "ɔɪ",
    "P": "p",
    "R": "r",
    "S": "s",
    "SH": "ʃ",
    "T": "t",
    "TH": "θ",
    "UH": "ʊ",
    "UW": "u",
    "V": "v",
    "W": "w",
    "Y": "j",
    "Z": "z",
    "ZH": "ʒ",
}


def _has_g2p_en() -> bool:
    try:
        import g2p_en  # noqa: F401

        return True
    except Exception:
        return False


def _find_espeak() -> list[str] | None:
    for name in ("espeak-ng", "espeak"):
        if shutil.which(name):
            return [name]
    # Windows host may only expose espeak-ng through WSL.
    if shutil.which("wsl"):
        for distro in ("Debian", "Ubuntu"):
            try:
                completed = subprocess.run(
                    ["wsl", "-d", distro, "espeak-ng", "--version"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
            except Exception:
                continue
            if completed.returncode == 0:
                return ["wsl", "-d", distro, "espeak-ng"]
    return None


def backend_available() -> bool:
    """Whether at least one G2P backend can be used."""
    if _has_g2p_en():
        return True
    return _find_espeak() is not None


def _g2p_with_g2p_en(text: str) -> str:
    from g2p_en import G2p

    g = G2p()
    prons = g(text)
    if not prons:
        return ""

    words: list[list[str]] = [[]]
    for item in prons:
        if item == " ":
            words.append([])
        else:
            words[-1].append(str(item))

    tokens: list[str] = []
    for word in words:
        if not word:
            continue
        ipa = "".join(_ARPABET_TO_IPA.get(p.rstrip("012"), p) for p in word)
        if ipa:
            tokens.append(ipa)
    return " ".join(tokens)


def _g2p_with_espeak(text: str, cmd: Sequence[str]) -> str:
    completed = subprocess.run(
        [*cmd, "-q", "--ipa"],
        input=text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    if completed.returncode != 0:
        return ""
    return completed.stdout.strip()


def g2p(text: str) -> str:
    """Convert ``text`` to IPA. Returns ``""`` on any failure."""
    try:
        if not text or not str(text).strip():
            return ""

        text = str(text)

        if _has_g2p_en():
            try:
                result = _g2p_with_g2p_en(text)
                if result:
                    return result
            except Exception:
                pass

        cmd = _find_espeak()
        if cmd is not None:
            try:
                result = _g2p_with_espeak(text, cmd)
                if result:
                    return result
            except Exception:
                pass

        return ""
    except Exception:
        return ""


__all__ = ["g2p", "backend_available"]
