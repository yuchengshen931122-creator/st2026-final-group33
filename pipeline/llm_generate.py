"""LLM track, step 1: one prompt per surviving mutant, one answer per prompt.

For every baseline survivor of the target modules the same template
(llm/prompt_template.md) is filled with the module source, the mutant diff and
the module's upstream test file. Prompt, raw answer and call metadata are all
saved, so the run can be audited and the filters can be re-run without calling
the model again.

Attempt 2 (`--attempt 2`) is a single repair round: candidates that failed a
filter in attempt 1 get their previous answer and the filter's verdict appended.

Usage:
    python -m pipeline.llm_generate --run opus-5-5 --model claude-opus-5-5
    python -m pipeline.llm_generate --run opus-5-5 --attempt 2
    python -m pipeline.llm_generate --run opus-5-5 --backend files   # only write prompts
Output:
    llm/runs/<run>/manifest.json
    llm/runs/<run>/<module>/<line>.<index>.a<attempt>.{prompt,response}.md, .meta.json
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import json
from pathlib import Path
import subprocess

from .config import LLM_DIR, RESULTS, TARGET, TARGET_MODULES, slug, upstream_test_file
from .killmatrix import baseline_survivors
from .llm_client import DEFAULT_MODEL, EFFORT, ask, pick_backend
from .mutants import Mutant, diff, original_source

RUNS = LLM_DIR / "runs"

REPAIR = """

## Your previous answer

{previous}

## What happened when it was checked

{feedback}

Answer again, in the same format, with a corrected test (or `EQUIVALENT:` /
`NO_SPEC_TEST:` if you now conclude that no such test exists).
"""


def test_name(mutant: Mutant) -> str:
    return f"test_kill_{slug(mutant.module).replace('.', '_')}_{mutant.line}_{mutant.index}"


def stem(mutant: Mutant, attempt: int) -> str:
    return f"{mutant.line}.{mutant.index}.a{attempt}"


def build_prompt(mutant: Mutant) -> str:
    template = (LLM_DIR / "prompt_template.md").read_text(encoding="utf-8")
    test_file = upstream_test_file(mutant.module)
    tests = (TARGET / test_file).read_text(encoding="utf-8") if test_file else "# (none)"
    return template.format(
        module=mutant.module,
        source=original_source(mutant.module).rstrip(),
        mutant_id=mutant.id,
        diff=diff(mutant).rstrip(),
        test_file=test_file or "-",
        tests=tests.rstrip(),
        test_name=test_name(mutant),
    )


def feedback_for(run: str, mutant: Mutant) -> str | None:
    """Why attempt 1 was not kept, or None if it needs no repair."""
    f = RESULTS / "llm" / run / f"{slug(mutant.module)}.json"
    if not f.exists():
        return None
    for c in json.loads(f.read_text(encoding="utf-8"))["candidates"]:
        if c["mutant"] == mutant.id and c["attempt"] == 1:
            return c.get("feedback")
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True, help="name of this run, e.g. opus-5-5")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--backend", choices=["api", "cli", "files"])
    ap.add_argument("--attempt", type=int, default=1, choices=[1, 2])
    ap.add_argument("--modules", nargs="*", default=TARGET_MODULES)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--limit", type=int, help="only the first N mutants (smoke test)")
    args = ap.parse_args()
    backend = args.backend or pick_backend()
    run_dir = RUNS / args.run
    run_dir.mkdir(parents=True, exist_ok=True)

    manifest_file = run_dir / "manifest.json"
    template = (LLM_DIR / "prompt_template.md").read_bytes()
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=TARGET, capture_output=True, text=True
    ).stdout.strip()
    if manifest_file.exists():
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        if manifest["model"] != args.model:
            raise SystemExit(f"run '{args.run}' was started with model {manifest['model']}")
    else:
        manifest = {
            "run": args.run,
            "model": args.model,
            "effort": EFFORT,
            "backend": backend,
            "started": datetime.date.today().isoformat(),
            "upstream_commit": commit,
            "prompt_template_sha256": hashlib.sha256(template).hexdigest(),
        }
        manifest_file.write_text(
            json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n"
        )

    todo: list[tuple[Mutant, Path, str]] = []
    for mutant in baseline_survivors(args.modules)[: args.limit]:
        base = run_dir / slug(mutant.module) / stem(mutant, args.attempt)
        base.parent.mkdir(parents=True, exist_ok=True)
        prompt = build_prompt(mutant)
        if args.attempt == 2:
            feedback = feedback_for(args.run, mutant)
            if not feedback:
                continue
            previous = (base.parent / f"{stem(mutant, 1)}.response.md").read_text(encoding="utf-8")
            prompt += REPAIR.format(previous=previous.strip(), feedback=feedback)
        prompt_file = base.with_name(base.name + ".prompt.md")
        prompt_file.write_text(prompt, encoding="utf-8", newline="\n")
        if not base.with_name(base.name + ".response.md").exists():
            todo.append((mutant, base, prompt))

    print(
        f"attempt {args.attempt}: {len(todo)} prompts to answer with {args.model} "
        f"via backend '{backend}'",
        flush=True,
    )
    if backend == "files" or not todo:
        return

    def one(item: tuple[Mutant, Path, str]) -> str:
        mutant, base, prompt = item
        try:
            answer = ask(prompt, args.model, backend)
        except Exception as err:  # noqa: BLE001 - one failed call must not stop the run
            return f"{mutant.id}: ERROR {err}"
        base.with_name(base.name + ".response.md").write_text(
            answer.text, encoding="utf-8", newline="\n"
        )
        base.with_name(base.name + ".meta.json").write_text(
            json.dumps(answer.meta(), indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        return f"{mutant.id}: {answer.seconds:.0f}s, {answer.output_tokens} output tokens"

    with ThreadPoolExecutor(args.parallel) as pool:
        for line in pool.map(one, todo):
            print("  " + line, flush=True)


if __name__ == "__main__":
    main()
