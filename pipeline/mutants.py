"""Mutant generation with mutmut.

mutmut (2.5.1) decides which mutants exist and what each one looks like. We
call its engine directly instead of `mutmut run`, because `mutmut run` checks
one mutant at a time and rewrites the source file in place; here every mutant
becomes a plain string that a worker can drop into its own copy of the library.
`pipeline/crosscheck.py` verifies that both ways give the same verdicts.

A mutant is named "<module>:<line>.<index>", e.g. "email:57.0" is the first
mutation mutmut makes on line 57 of email.py. The name is stable as long as the
pinned upstream commit does not change.
"""

from __future__ import annotations

from dataclasses import dataclass
import difflib
from functools import lru_cache
import warnings

from .config import TARGET, module_file

with warnings.catch_warnings():
    warnings.simplefilter("ignore")  # glob2, a mutmut dependency, has an invalid escape sequence
    import mutmut


@dataclass(frozen=True)
class Mutant:
    module: str
    line: int  # 1-based line in the original file
    index: int  # n-th mutation on that line
    source: str  # full mutated source of the module

    @property
    def id(self) -> str:
        return f"{self.module}:{self.line}.{self.index}"


@lru_cache(maxsize=None)
def original_source(module: str) -> str:
    return (TARGET / module_file(module)).read_text(encoding="utf-8")


@lru_cache(maxsize=None)
def enumerate_mutants(module: str) -> tuple[Mutant, ...]:
    """All mutants mutmut generates for one module, in source order."""
    rel = module_file(module).as_posix()
    src = original_source(module)
    out = []
    for mid in mutmut.list_mutations(mutmut.Context(source=src, filename=rel)):
        mutated, count = mutmut.mutate(mutmut.Context(source=src, filename=rel, mutation_id=mid))
        if count != 1 or mutated == src:
            raise RuntimeError(f"mutmut produced no change for {rel} {mid}")
        out.append(Mutant(module, mid.line_number + 1, mid.index, mutated))
    ids = [m.id for m in out]
    if len(set(ids)) != len(ids):
        raise RuntimeError(f"duplicate mutant ids in {module}")
    return tuple(out)


def get_mutant(mutant_id: str) -> Mutant:
    module = mutant_id.rsplit(":", 1)[0]
    for m in enumerate_mutants(module):
        if m.id == mutant_id:
            return m
    raise KeyError(mutant_id)


def diff(mutant: Mutant, context: int = 3) -> str:
    """Unified diff original -> mutant, as shown in prompts and reports."""
    rel = module_file(mutant.module).as_posix()
    lines = difflib.unified_diff(
        original_source(mutant.module).splitlines(keepends=True),
        mutant.source.splitlines(keepends=True),
        fromfile=f"a/{rel}",
        tofile=f"b/{rel}",
        n=context,
    )
    return "".join(lines)


def changed_lines(mutant: Mutant) -> tuple[str, str]:
    """(original text, mutated text) of the lines the mutant touches."""
    a = original_source(mutant.module).splitlines()
    b = mutant.source.splitlines()
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    old, new = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            old += a[i1:i2]
            new += b[j1:j2]
    return "\n".join(s.strip() for s in old), "\n".join(s.strip() for s in new)
