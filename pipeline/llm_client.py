"""One LLM call: prompt in, text out. Three interchangeable backends.

    api    the Anthropic Python SDK (needs ANTHROPIC_API_KEY or an `ant auth login` profile)
    cli    `claude -p` (Claude Code in headless mode, uses the Claude Code login)
    files  no call at all: the prompt file is answered outside this script and the
           answer is dropped next to it as <id>.response.md (used when neither
           credential is available on the machine that runs the pipeline)

Every backend receives exactly the same system prompt and user prompt, with all
tools disabled, so the answer depends on the prompt only.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
import shutil
import subprocess
import time

from .config import LLM_DIR

DEFAULT_MODEL = "claude-opus-5-5"
EFFORT = "medium"
MAX_TOKENS = 16000
# Models for which the API can re-run a declined request on a fallback model.
SERVER_FALLBACK_MODELS = {
    "claude-opus-5-5",
    "claude-opus-5",
    "claude-sonnet-5-5",
    "claude-fable-5-1",
    "claude-fable-5-2",
}


def system_prompt() -> str:
    return (LLM_DIR / "system_prompt.md").read_text(encoding="utf-8").strip()


@dataclass
class Answer:
    text: str
    model: str
    backend: str
    seconds: float
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None
    stop_reason: str | None = None

    def meta(self) -> dict:
        d = asdict(self)
        d.pop("text")
        return d


def pick_backend() -> str:
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return "api"
    if shutil.which("claude"):
        return "cli"
    return "files"


def _call_api(prompt: str, model: str) -> Answer:
    import anthropic

    client = anthropic.Anthropic()
    request = dict(
        model=model,
        max_tokens=MAX_TOKENS,
        system=system_prompt(),
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": EFFORT},
    )
    t0 = time.time()
    for attempt in range(4):
        try:
            if model in SERVER_FALLBACK_MODELS:
                # If a safety classifier declines the request, let the API retry it on a
                # fallback model instead of returning an empty answer.
                resp = client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request
                )
            else:
                resp = client.messages.create(**request)
            break
        except anthropic.RateLimitError:
            time.sleep(20 * (attempt + 1))
        except anthropic.APIStatusError as err:
            if err.status_code < 500 or attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))
        except anthropic.APIConnectionError:
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))
    else:
        raise RuntimeError("rate limited four times in a row")
    text = "".join(block.text for block in resp.content if block.type == "text")
    if resp.stop_reason == "refusal":
        text = ""
    return Answer(
        text,
        resp.model,
        "api",
        time.time() - t0,
        resp.usage.input_tokens,
        resp.usage.output_tokens,
        None,
        resp.stop_reason,
    )


def _call_cli(prompt: str, model: str) -> Answer:
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError("the `claude` command is not installed")
    cmd = [
        exe,
        "-p",
        "--model",
        model,
        "--effort",
        EFFORT,
        "--system-prompt",
        system_prompt(),
        "--tools",
        "",
        "--output-format",
        "json",
        "--no-session-persistence",
        "--setting-sources",
        "",
        "--strict-mcp-config",
        "--disable-slash-commands",
    ]
    # Run it as a standalone program, not as a child of another Claude Code session.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    t0 = time.time()
    proc = subprocess.run(
        cmd,
        input=prompt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=900,
        env=env,
    )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as err:
        raise RuntimeError(
            f"claude -p gave no JSON: {proc.stdout[-300:]} {proc.stderr[-300:]}"
        ) from err
    if data.get("is_error"):
        raise RuntimeError(f"claude -p failed: {data.get('result')}")
    usage = data.get("usage", {})
    tokens_in = sum(
        usage.get(k, 0) or 0
        for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    )
    served = next(iter(data.get("modelUsage") or {}), model)
    return Answer(
        data.get("result", ""),
        served,
        "cli",
        time.time() - t0,
        tokens_in,
        usage.get("output_tokens"),
        data.get("total_cost_usd"),
        data.get("stop_reason"),
    )


def ask(prompt: str, model: str = DEFAULT_MODEL, backend: str | None = None) -> Answer:
    backend = backend or pick_backend()
    if backend == "api":
        return _call_api(prompt, model)
    if backend == "cli":
        return _call_cli(prompt, model)
    raise ValueError(f"backend '{backend}' makes no call")
