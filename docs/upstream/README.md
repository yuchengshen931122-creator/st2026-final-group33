# Upstream reports

What has been sent to python-validators/validators, how it relates to what upstream
already had, what was corrected, and what was opened afterwards. Every reproduction
is taken from `docs/findings.json` and is re-run by `python -m pipeline.findings`. The
upstream state was read from GitHub on 2026-11-24.

## Sent

| Finding | Where | Sent | State | Older upstream item on the same subject |
|---|---|---|---|---|
| F-01 quoted pairs in e-mail local parts | issue [#582](https://github.com/python-validators/validators/issues/582), PR [#585](https://github.com/python-validators/validators/pull/585) | 2026-11-21 | **closed by us** on 2026-11-24 | issue [#580](https://github.com/python-validators/validators/issues/580) and PR [#581](https://github.com/python-validators/validators/pull/581) by another contributor, opened 19 minutes earlier |
| F-05 repeated brackets around address literals (e-mail part) | issue [#583](https://github.com/python-validators/validators/issues/583), PR [#586](https://github.com/python-validators/validators/pull/586) | 2026-11-21 | **closed by us** on 2026-11-24 | PR [#535](https://github.com/python-validators/validators/pull/535) by a project collaborator (2026-10-22), which covers `email` and `hostname` |
| scheme of a URI compared case-sensitively (`uri`, outside the six target modules) | issue [#584](https://github.com/python-validators/validators/issues/584), PR [#587](https://github.com/python-validators/validators/pull/587) | 2026-11-21 | **closed by us** on 2026-11-24 | PR [#538](https://github.com/python-validators/validators/pull/538) (2026-10-22), the same change with more tests |
| F-09 `private` ignored for IPv6 hosts | Security discussion [#591](https://github.com/python-validators/validators/discussions/591) ([text](F-09-private-flag-ipv6.md)) | 2026-11-24 | open; history added on 2026-11-24, [pointer to #592](https://github.com/python-validators/validators/discussions/591#discussioncomment-20140249) on 2026-12-04 | PRs [#451](https://github.com/python-validators/validators/pull/451) to [#453](https://github.com/python-validators/validators/pull/453) added `private` to `ipv6()`; closed unmerged on 2026-10-10 with a request for one rebased PR that keeps or documents the semantics of `private` |

The three issue and pull-request pairs of 2026-11-21 were sent without a search for
existing items, and each one repeated something upstream already had. Two of the pull
requests also had a fault of their own, found in the second review and confirmed by
running the branches side by side:

- **PR #585** changed `_username_regex` in `url.py` as well as in `email.py`. With that
  change `url('http://a\"b@example.com/')` became valid, although RFC 3986 3.2.1 has no
  quoted pair (the opposite of finding F-18). PR #581 leaves `url.py` alone.
- **PR #586** replaced the strip by `domain_part[1:-1]`. On `master`
  `email('user@[2001:db8::1%]]', ipv6_address=True)` is invalid; with the change it was
  valid. PR #535 rejects it.

All three pairs were closed on 2026-11-24 with a comment that points to the older item and
names the fault; the texts and links are in [corrections.md](corrections.md).

## Findings that upstream already knew

8 of the 21 findings were the subject of an upstream issue or pull request on 2026-11-24:
F-01 (#580, #581), F-03 (a maintainer kept the one-`@` rule when closing PR #515), F-04
(PR #526, which a maintainer intends to merge), F-05 and F-07 (PR #535), F-08 (PR #544),
F-09 (PRs #451 to #453, closed) and F-10 (issue #567, PR #568). For these the project
confirms a known problem and adds tests; it did not discover it. No upstream item, open
or closed, was found for the other 13.

Three reports that had been drafted here were therefore deleted instead of sent: the
63-character host label (PR #544), brackets in `hostname()` (PR #535) and the tagged
IPv6 literal in e-mail addresses (PR #526).

## Opened on 2026-11-24, after the corrections

Three fixes, each prepared on its own branch with tests and checked with upstream's own
tool chain before it was sent (how: [prepared/README.md](prepared/README.md)). They were
opened with the account owner's approval.

| Finding | Pull request | State | Why this one |
|---|---|---|---|
| F-09 | [#592](https://github.com/python-validators/validators/pull/592) Apply the private flag to IPv6 hosts in hostname() and url() ([description](prepared/01-ipv6-private-flag.md)) | open | the single pull request a maintainer asked for when closing #451 to #453 |
| F-13 | [#593](https://github.com/python-validators/validators/pull/593) Reject IDN labels that start or end with a hyphen ([description](prepared/02-reject-idn-edge-hyphens.md)) | open | no upstream item; four lines |
| F-11, F-12 | [#594](https://github.com/python-validators/validators/pull/594) Reject card numbers of impossible length in card_number() ([description](prepared/03-card-number-length.md)) | open | no upstream item; four lines |

Upstream's CI does not run for a pull request from a fork until a maintainer approves it
(the workflow runs show `action_required`), so the checks listed in `prepared/README.md`
are our own runs of the same commands; on 4 December all three branches also passed
upstream's suite on Python 3.11, 3.12, 3.13 and 3.14. By then no maintainer had reviewed
them. A contributor reviewed #592 (agreed, suggested tests that pin the documentation
ranges) and #594 (agreed, no request). With the account owner's approval the suggested
tests were pushed to #592 and both reviews were answered on 4 December
([review-replies.md](review-replies.md)). On 13 December another contributor reviewed #593
(agreed, noted that the encoded form of such a label is still accepted); that review is not
answered yet. Whether and when the three are merged is the maintainers' decision.

Not planned as bug reports: F-03, F-14, F-15 and F-21 are deviations where there is
evidence of a choice; they would be raised as questions. F-02, F-06 and F-16 to F-20 have
not been prepared.

Each report states that an AI assistant helped to prepare it.
