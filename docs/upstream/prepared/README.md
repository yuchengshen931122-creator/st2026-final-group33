# Pull requests prepared for upstream (opened on 2026-11-24)

Three fixes for python-validators/validators, each on a branch cut from upstream `master`
(`22786cc`). They were prepared and checked here first and then opened, with the account
owner's approval, as [#592](https://github.com/python-validators/validators/pull/592), [#593](https://github.com/python-validators/validators/pull/593) and [#594](https://github.com/python-validators/validators/pull/594). Each `.md` file is
the pull-request description, each `.patch` file the complete change.

| # | Finding | Title | Change | New test cases (failing on master) |
|---|---|---|---|---|
| 1 | F-09 | [Apply the private flag to IPv6 hosts in hostname() and url()](01-ipv6-private-flag.md) | `ipv6()` gets `private`; `hostname()` passes it on; IPv4 behaviour untouched | 45 (42) |
| 2 | F-13 | [Reject IDN labels that start or end with a hyphen](02-reject-idn-edge-hyphens.md) | 4 lines in `domain()` | 19 (13) |
| 3 | F-11, F-12 | [Reject card numbers of impossible length in card_number()](03-card-number-length.md) | 4 lines in `card_number()` | 9 (7) |

## Why these three

- **F-09** is what a maintainer asked for when closing #451 to #453: one pull request,
  rebased on `master`, that keeps the existing semantics of `private`, with tests.
- **F-13** and **F-11 / F-12**: a search of the upstream tracker (open and closed items,
  24 November 2026) found nothing about either. Both are small and in the style of what
  upstream has merged recently ("Reject …" with regression tests).

## How each one was checked

Upstream's own development environment (`uv sync --group testing --group tooling
--group runner --group sast --extra crypto-eth-addresses`) and the commands its `tox`
configuration runs:

| Check | 1 (F-09) | 2 (F-13) | 3 (F-11, F-12) |
|---|---|---|---|
| `pytest .` (tests and doctests), Python 3.13 | 1,619 passed | 1,593 passed | 1,583 passed |
| `ruff check .` | clean | clean | clean |
| `ruff format --check .` | clean | clean | clean |
| `pyright .` | 0 errors | 0 errors | 0 errors |
| `bandit -c pyproject.toml -r .` | 0 issues | 0 issues | 0 issues |
| Merge with every open upstream pull request touching the same files (`git merge-tree`) | no conflict (#535, #537, #544, #579, #588) | no conflict (#548) | no conflict (#558, #568, #569) |
| Our own strict-xfail tests for the finding, run against the patched library | 6 of 6 now pass | 4 of 4 now pass | 5 of 5 now pass |
| Everything else in our test cases (924 at the time) against the patched library | unchanged | unchanged | unchanged |

Not checked locally: Python 3.11, 3.12 and 3.14 (upstream CI runs them), and the large
refactoring pull request #554, which touches every file.

For the second fix, the branch was also compared with `master` on 60,000 generated domain
names: the only verdicts that change are names with a non-ASCII label that starts or ends
with a hyphen.

## After opening

The branches are in the fork `yuchengshen931122-creator/validators`. Upstream's CI does
not run for a pull request from a fork until a maintainer approves it, so the table above
is what stands behind the three until then. Whether and when they are merged is the
maintainers' decision.
