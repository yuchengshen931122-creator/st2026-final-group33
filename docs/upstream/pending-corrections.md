# Corrections to what was sent upstream (prepared, not posted)

The second review found that the reports of 2026-11-21 repeat older upstream items and
that two of the pull requests have a fault (see [README.md](README.md)). The texts below
are what the team would post. **None of them has been posted.** They are public comments
on a third-party repository under a team member's account, so they wait for that
person's decision.

## 1. PR #585 and issue #582 (quoted pairs): close in favour of #580 and #581

> Closing this in favour of #580 / #581, which were opened a few minutes before ours and
> describe the same regression of af69a68.
>
> One thing in this pull request is wrong and should not be merged from here: it also
> changes `_username_regex` in `url.py`. With that change
> `url('http://a\"b@example.com/')` becomes valid, but RFC 3986 3.2.1 has no quoted pair
> (`userinfo = *( unreserved / pct-encoded / sub-delims / ":" )`), so `url()` is right to
> reject it today. #581 leaves `url.py` alone, which is the correct scope.
>
> Sorry for the duplicate; we should have searched first. (Prepared with the help of an
> AI assistant.)

## 2. PR #586 and issue #583 (repeated brackets): close in favour of #535

> Closing this in favour of #535, which is older, covers `hostname()` as well, and handles
> a case this pull request gets wrong.
>
> With `domain_part[1:-1]`, `email('user@[2001:db8::1%]]', ipv6_address=True)` becomes
> valid: the inner text is `2001:db8::1%]`, and the host check accepts a zone identifier
> of `]`. On `master` that address is rejected. So the sentence in #583 that the inner
> value "then fails the IP check because it still contains a bracket" is not true for
> this input.
>
> Sorry for the duplicate. (Prepared with the help of an AI assistant.)

## 3. PR #587 and issue #584 (case of the URI scheme): close in favour of #538

> Closing this in favour of #538, which is older and makes the same change. Sorry for the
> duplicate. (Prepared with the help of an AI assistant.)

## 4. Discussion #591 (`private` and IPv6): add the history

> A note on history that we missed when writing this: #451, #452 and #453 added a
> `private` parameter to `ipv6()` and were closed on 2026-10-10 with a request for a
> single pull request, rebased on `master`, that keeps the existing semantics of `private`
> (loopback, link-local and similar ranges count as private) or documents the change.
> The behaviour described above is what remains while that is open: `hostname()` and
> `url()` accept every IPv6 literal whatever the value of `private`. If it helps, we can
> prepare that single pull request with tests.

## 5. Card length (F-11, F-12): new issue

The text is in [draft-card-length.md](draft-card-length.md). Alternatively it can be a
comment on #567, which is about the digits of `card_number()`.
