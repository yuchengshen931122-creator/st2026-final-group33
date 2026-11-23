"""Paths and settings shared by every pipeline script.

The library under test is a git submodule (target/validators) pinned at one
upstream commit. Nothing in this repository ever edits it: mutants are applied
to throw-away copies under WORK.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target" / "validators"
SRC = TARGET / "src" / "validators"
OUR_TESTS = ROOT / "tests"
RESULTS = ROOT / "results"
LLM_DIR = ROOT / "llm"

# Scratch space for worker copies. Override with G33_WORK (must be outside the repo).
WORK = Path(os.environ.get("G33_WORK") or Path(tempfile.gettempdir()) / "g33-work")
PYTHON = sys.executable

# The upstream CI command is `pytest .` (tests + doctests, see target/validators/pyproject.toml).
UPSTREAM_SUITE = ["."]

# Seconds before a mutant run is declared a timeout (the clean suite takes about 6 s).
TIMEOUT_S = 90

# Modules chosen for the two test tracks (see docs/test-strategy.md, section 3).
TARGET_MODULES = ["email", "url", "hostname", "domain", "ip_address", "card"]


def all_modules() -> list[str]:
    """Every source module with code, e.g. 'email' or 'crypto_addresses/btc_address'."""
    mods = []
    for p in sorted(SRC.rglob("*.py")):
        if p.name == "__init__.py":
            continue
        mods.append(p.relative_to(SRC).with_suffix("").as_posix())
    return mods


def module_file(module: str) -> Path:
    """Path of a module's source file, relative to the target root."""
    return Path("src") / "validators" / f"{module}.py"


def slug(module: str) -> str:
    return module.replace("/", ".")


def upstream_test_file(module: str) -> str | None:
    """The upstream test file named after a module, if there is one (run first for speed)."""
    name = module.split("/")
    cand = Path("tests", *name[:-1], f"test_{name[-1]}.py")
    return cand.as_posix() if (TARGET / cand).exists() else None


def importers(module: str) -> list[str]:
    """Target modules whose code can call `module`: itself and everything that imports it.

    A mutant in `domain` can only be observed by tests of `domain`, `hostname`, `email`
    and `url`, because only those modules import it (directly or through each other).
    """
    import re

    def imports(mod: str) -> set[str]:
        src = (SRC / f"{mod}.py").read_text(encoding="utf-8")
        return set(re.findall(r"^from \.(\w+) import", src, re.M)) & set(TARGET_MODULES)

    reach = {module}
    changed = True
    while changed:
        changed = False
        for mod in TARGET_MODULES:
            if mod not in reach and imports(mod) & reach:
                reach.add(mod)
                changed = True
    return [m for m in TARGET_MODULES if m in reach]
