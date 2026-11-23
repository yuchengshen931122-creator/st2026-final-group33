# Upstream reports

What has been sent to python-validators/validators, how it relates to what upstream
already had, and what is prepared but not sent. Every reproduction is taken from
`docs/findings.json` and is re-run by `python -m pipeline.findings`. The upstream state
below was read from GitHub on 2026-11-24 during the second review
(`docs/review/findings-and-llm-review.md`).

## Sent

| Finding | Where | Date | State | Older upstream item on the same subject |
|---|---|---|---|---|
| F-01 quoted pairs in e-mail local parts | issue [#582](https://github.com/python-validators/validators/issues/582), PR [#585](https://github.com/python-validators/validators/pull/585) | 2026-11-21 | open, not reviewed | issue [#580](https://github.com/python-validators/validators/issues/580) and PR [#581](https://github.com/python-validators/validators/pull/581) by another contributor, opened 19 minutes earlier |
| F-05 repeated brackets around address literals (e-mail part) | issue [#583](https://github.com/python-validators/validators/issues/583), PR [#586](https://github.com/python-validators/validators/pull/586) | 2026-11-21 | open, not reviewed | PR [#535](https://github.com/python-validators/validators/pull/535) by a maintainer (2026-10-22), which covers `email` and `hostname` |
| scheme of a URI compared case-sensitively (`uri`, outside the six target modules) | issue [#584](https://github.com/python-validators/validators/issues/584), PR [#587](https://github.com/python-validators/validators/pull/587) | 2026-11-21 | open, not reviewed | PR [#538](https://github.com/python-validators/validators/pull/538) (2026-10-22) |
| F-09 `private` ignored for IPv6 hosts | Security discussion [#591](https://github.com/python-validators/validators/discussions/591) ([text](F-09-private-flag-ipv6.md)) | 2026-11-24 | open | PRs [#451](https://github.com/python-validators/validators/pull/451) to [#453](https://github.com/python-validators/validators/pull/453) added `private` to `ipv6()`; closed unmerged on 2026-10-10 with a request for one rebased PR that keeps or documents the semantics of `private` |

The three issue and pull-request pairs of 2026-11-21 were sent without a search for
existing items, and each one repeats something upstream already had. Two of the pull
requests also have a fault of their own, found in the second review:

- **PR #585** changes `_username_regex` in `url.py` as well as in `email.py`. With that
  change `url('http://a\"b@example.com/')` would become valid, although RFC 3986 3.2.1
  has no quoted pair (the opposite of finding F-18). PR #581 leaves `url.py` alone.
- **PR #586** replaces the strip by `domain_part[1:-1]`. On `master`
  `email('user@[2001:db8::1%]]', ipv6_address=True)` is invalid; with the change the inner
  text is `2001:db8::1%]`, which the host check accepts. The sentence in issue #583 that
  says the inner value "then fails the IP check" is wrong for this input. PR #535 has an
  explicit check for it.

What should be posted about this is written out in
[pending-corrections.md](pending-corrections.md). Nothing in that file has been posted;
it is waiting for a decision of the account owner.

## Findings that upstream already knew

8 of the 21 findings were the subject of an upstream issue or pull request on 2026-11-24:
F-01 (#580, #581), F-03 (a maintainer kept the one-`@` rule when closing PR #515), F-04
(PR #526, which a maintainer intends to merge), F-05 and F-07 (PR #535), F-08 (PR #544),
F-09 (PRs #451 to #453, closed) and F-10 (issue #567, PR #568). For these the project
confirms a known problem and adds tests; it did not discover it. No open upstream item
was found for the other 13.

Three reports that had been drafted here were therefore deleted instead of sent: the
63-character host label (PR #544), brackets in `hostname()` (PR #535) and the tagged
IPv6 literal in e-mail addresses (PR #526).

## Prepared, not sent

| Draft | Findings | State |
|---|---|---|
| [draft-card-length.md](draft-card-length.md) | F-11, F-12 | new to upstream as far as the search shows; the digit part of the earlier draft was dropped because of issue #567 |

Not planned as bug reports: F-03, F-14, F-15 and F-21 are deviations where there is
evidence of a choice; they would be raised as questions. F-02, F-06, F-13 and F-16 to
F-20 have not been drafted.

Each report states that an AI assistant helped to prepare it.
