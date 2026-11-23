# Upstream reports

What has been sent to python-validators/validators, and what is prepared but not sent.
Every reproduction below is taken from `docs/findings.json` and is re-run by
`python -m pipeline.findings`.

## Sent

| Finding | Where | Date | State |
|---|---|---|---|
| F-01 quoted pairs in e-mail local parts | issue [#582](https://github.com/python-validators/validators/issues/582), PR [#585](https://github.com/python-validators/validators/pull/585) | 2026-11-21 | open, not reviewed |
| F-05 repeated brackets around address literals (e-mail part) | issue [#583](https://github.com/python-validators/validators/issues/583), PR [#586](https://github.com/python-validators/validators/pull/586) | 2026-11-21 | open, not reviewed |
| scheme of a URI compared case-sensitively (`uri`, outside the six target modules) | issue [#584](https://github.com/python-validators/validators/issues/584), PR [#587](https://github.com/python-validators/validators/pull/587) | 2026-11-21 | open, not reviewed |
| F-09 `private` ignored for IPv6 hosts | Security discussion [#591](https://github.com/python-validators/validators/discussions/591) ([text](F-09-private-flag-ipv6.md)) | 2026-11-24 | open |

## Prepared, not sent

The remaining findings are reported a few at a time, so that a volunteer project is not
handed twenty issues in one week. The next batch is drafted here:

| Draft | Findings | Why these first |
|---|---|---|
| [draft-card-digits-and-length.md](draft-card-digits-and-length.md) | F-10, F-11, F-12 | clear-cut, one small fix, payment data |
| [draft-hostname-label-63.md](draft-hostname-label-63.md) | F-08 | a valid host name is rejected; one-character fix in a regular expression |
| [draft-hostname-brackets.md](draft-hostname-brackets.md) | F-05 (hostname part), F-07 | same root cause as #583, in `hostname()` |
| [draft-email-ipv6-literal.md](draft-email-ipv6-literal.md) | F-04 | the standard form of an IPv6 address literal is rejected |

Later: F-06, F-13, F-16 to F-20. Not planned: F-02, F-03, F-14, F-15, F-21 are
deviations where upstream made or inherited a choice; they would be raised as
questions, not as bug reports.

Each report states that an AI assistant helped to prepare it.
