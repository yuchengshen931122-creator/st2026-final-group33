# Corrections posted upstream on 2026-11-24

The second review found that the reports of 2026-11-21 repeated older upstream items and
that two of the pull requests had a fault (see [README.md](README.md)). Before anything
was posted, both faults were checked again by running upstream `master`, our branches and
the older pull requests side by side:

| Input | master | ours | the older PR |
|---|---|---|---|
| `url('http://a\\"b@example.com/')` | invalid | **valid** (#585) | invalid (#581) |
| `email('user@[2001:db8::1%]]', ipv6_address=True)` | invalid | **valid** (#586) | invalid (#535) |

The comments below were then posted from the group leader's account, with the account
owner's approval, and the items were closed.

| Item | Action | Comment |
|---|---|---|
| PR #585 | closed in favour of #581; says that the `url.py` part was wrong and why | [comment](https://github.com/python-validators/validators/pull/585#issuecomment-7118299025) |
| issue #582 | closed as a duplicate of #580 | [comment](https://github.com/python-validators/validators/issues/582#issuecomment-7118300026) |
| PR #586 | closed in favour of #535; shows the input it would wrongly accept | [comment](https://github.com/python-validators/validators/pull/586#issuecomment-7118301127) |
| issue #583 | closed; corrects the sentence about the inner value failing the IP check | [comment](https://github.com/python-validators/validators/issues/583#issuecomment-7118302122) |
| PR #587 | closed in favour of #538 | [comment](https://github.com/python-validators/validators/pull/587#issuecomment-7118305569) |
| issue #584 | closed; #538 already fixes it | [comment](https://github.com/python-validators/validators/issues/584#issuecomment-7118306545) |
| discussion #591 | history added: #451 to #453 and what the maintainer asked for | [comment](https://github.com/python-validators/validators/discussions/591#discussioncomment-19844259) |
| discussion #591 (2026-12-04) | one-line pointer to the fix, pull request #592 | [comment](https://github.com/python-validators/validators/discussions/591#discussioncomment-20140249) |

Each comment says that it was prepared with the help of an AI assistant.
