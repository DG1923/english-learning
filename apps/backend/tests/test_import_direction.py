"""Guard-rail test for clean-architecture import direction.

Scans every ``.py`` file under ``src/`` and asserts the layer import rules from
``docs/clean-archiecture.md`` §1. Uses the ``ast`` module so the check does
not depend on importing the (possibly broken) package.

Rules enforced:
* ``domain/`` files must not import from ``api``, ``application``, ``infra``.
  ``shared/`` imports are allowed everywhere.
* ``domain/<subdomain>/`` files must not import a *sibling* domain subpackage.
* ``application/`` files must not import from ``api`` or from a sibling
  ``application/`` module (combine them in the owning application or the
  composition root instead).
* ``infra/`` files must not import from ``api`` or ``application``.

``shared/`` and ``settings/`` are unconstrained.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Iterable

SRC = Path(__file__).resolve().parents[1] / "src"
PACKAGE = "english_learning_api"
PKG_DIR = SRC / PACKAGE


def _is_internal(mod: str) -> bool:
    return mod == PACKAGE or mod.startswith(PACKAGE + ".")


def _classify(mod: str) -> tuple[str | None, str | None]:
    """Return (layer, subpackage) for an internal module path.

    ``share`` is treated as ``infra``. ``shared``/``settings`` are their own
    layers (unconstrained). For ``domain``, ``subpackage`` is the first
    directory under ``domain/`` when the imported target lives in one.
    """
    if not _is_internal(mod):
        return None, None
    rel = mod[len(PACKAGE) + 1:] if mod.startswith(PACKAGE + ".") else ""
    parts = rel.split(".") if rel else []
    if not parts:
        return None, None
    layer = parts[0]
    if layer == "share":
        layer = "infra"
    sub: str | None = None
    if layer == "domain" and len(parts) >= 2:
        cand = PKG_DIR / "domain" / parts[1]
        if cand.is_dir():
            sub = parts[1]
    if layer == "infra" and len(parts) >= 2:
        cand = PKG_DIR / parts[0] / parts[1] if (PKG_DIR / parts[0]).is_dir() else None
        # map share dir name
        base_dir = "share" if parts[0] == "infra" and not (PKG_DIR / "infra").is_dir() else parts[0]
        cand = PKG_DIR / base_dir / parts[1]
        if cand.is_dir():
            sub = parts[1]
    return layer, sub


def _file_layer(path: Path) -> tuple[str | None, str | None]:
    rel = path.relative_to(PKG_DIR).parts
    if not rel:
        return None, None
    layer = rel[0]
    if layer == "share":
        layer = "infra"
    sub: str | None = None
    if layer == "domain" and len(rel) >= 2 and (PKG_DIR / rel[0] / rel[1]).is_dir():
        sub = rel[1]
    if layer == "infra" and len(rel) >= 2 and (PKG_DIR / rel[0].replace("infra", "share") / rel[1]).is_dir():
        # best-effort for share layout
        sub = rel[1]
    return layer, sub


def _resolve_relative(node: ast.ImportFrom, file_path: Path) -> str | None:
    src_parts = list(file_path.relative_to(SRC).with_suffix("").parts)
    package_parts = src_parts[:-1]
    level = node.level or 0
    if level == 0:
        return node.module
    # base package after walking up `level` steps
    if level - 1 >= len(package_parts):
        base = []
    else:
        base = package_parts[: len(package_parts) - level + 1]
    if node.module:
        base = base + node.module.split(".")
    if not base or base[0] != PACKAGE:
        # relative import could still land inside package only if base starts with package
        pass
    mod = ".".join(base)
    return mod if _is_internal(mod) else None


def _internal_modules(tree: ast.AST, file_path: Path) -> Iterable[str]:
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if _is_internal(alias.name):
                    out.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                mod = _resolve_relative(node, file_path)
                if mod and _is_internal(mod):
                    out.append(mod)
                    # names may be submodules of the resolved package
                    for alias in node.names:
                        if not alias.name.startswith("*"):
                            cand = mod + "." + alias.name
                            if _is_internal(cand):
                                out.append(cand)
            else:
                if node.module and _is_internal(node.module):
                    out.append(node.module)
                    for alias in node.names:
                        if not alias.name.startswith("*"):
                            cand = node.module + "." + alias.name
                            if _is_internal(cand):
                                out.append(cand)
    return out


def test_import_direction() -> None:
    violations: list[str] = []
    py_files = sorted(PKG_DIR.rglob("*.py"))
    for path in py_files:
        layer, sub = _file_layer(path)
        if layer not in {"domain", "application", "infra"}:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:  # pragma: no cover - defensive
            violations.append(f"{path}: syntax error {exc}")
            continue
        for mod in _internal_modules(tree, path):
            mod_layer, mod_sub = _classify(mod)
            if mod_layer is None:
                continue
            if mod_layer == "shared":
                continue
            if mod_layer == "settings":
                continue
            rel_path = path.relative_to(PKG_DIR).as_posix()

            if layer == "domain":
                if mod_layer in {"api", "application", "infra"}:
                    violations.append(
                        f"{rel_path}: domain imports {mod_layer} ({mod})"
                    )
                # sibling domain subpackages
                if (
                    mod_layer == "domain"
                    and sub is not None
                    and mod_sub is not None
                    and mod_sub != sub
                ):
                    violations.append(
                        f"{rel_path}: domain/{sub} imports sibling domain/{mod_sub} ({mod})"
                    )

            elif layer == "application":
                if mod_layer == "api":
                    violations.append(
                        f"{rel_path}: application imports api ({mod})"
                    )
                if mod_layer == "application" and mod != f"{PACKAGE}.application":
                    # Same-file self reference (e.g. __init__) is not a leak;
                    # anything else couples two use cases — combine them in
                    # the owning application or the composition root.
                    violations.append(
                        f"{rel_path}: application imports sibling application ({mod})"
                    )

            elif layer == "infra":
                if mod_layer in {"api", "application"}:
                    violations.append(
                        f"{rel_path}: infra imports {mod_layer} ({mod})"
                    )
                # sibling infra systems skipped for current flat layout.

    assert not violations, "Import-direction violations:\n" + "\n".join(violations)
