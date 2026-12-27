# Reviews of our upstream pull requests, and prepared replies

State on 2026-12-27. No maintainer has reviewed #592, #593 or #594 yet, and upstream
`master` still stands at 22786cc. Each of the three pull requests has a review from another
contributor (not a maintainer).

## #592 (F-09, `private` for IPv6 hosts)

Review by a contributor, 2026-11-27, "COMMENTED": verified the branch locally (166 tests),
probed the boundaries through `url()`, and agreed with the approach, including the
IPv4-mapped delegation and the handling of zone identifiers. One suggestion:

> documentation and transition ranges classify as public here
> [...] A parametrize row or two (2001:db8::/32 accepted with private=False, maybe an
> [::ffff:...] row alongside) would keep that parity from drifting accidentally in
> either direction.

**Pushed to #592 on 2026-12-04** (with the account owner's approval): a follow-up commit (`38f7e44`) on the branch `ipv6-private-flag`
([01b-ipv6-documentation-ranges.patch](prepared/01b-ipv6-documentation-ranges.patch))
that adds exactly those rows: `2001:db8::1`, `2001:db8::/32` and `::ffff:192.0.2.1` to the
public IPv6 cases of `tests/test_ip_address.py`, and `http://[2001:db8::1]/` to the public
cases of `tests/test_url.py`. No source change. Checked with upstream's tool chain:
`pytest .` 1,623 passed, Ruff, Ruff format and Pyright clean. The behaviour was checked
first: on the branch, `ipv6('2001:db8::1', private=False)` and
`ipv4('192.0.2.1', private=False)` are both valid, so the new rows document what the
change already does.

Reply, [posted on 2026-12-04](https://github.com/python-validators/validators/pull/592#issuecomment-7415667288):

> Thanks for checking this so carefully. Agreed on the documentation ranges: the new
> rows pin `2001:db8::/32` and `::ffff:192.0.2.1` as public, the same as `192.0.2.0/24`
> for `ipv4()`, so the parity is now tested in both directions. 6to4 (`2002::/16`) and
> NAT64 (`64:ff9b::/96`) stay out of the list, as described above; happy to add them if
> the maintainers want them treated as private. (Prepared with the help of an AI
> assistant.)

## #594 (F-11, F-12, card number length)

Review by the same contributor, 2026-11-29, "COMMENTED": verified the branch (137 card
tests and the doctests), confirmed the boundaries and that the brand validators are not
affected. One observation, explicitly "not a request": the 2017 edition of ISO/IEC 7812-1
would imply a floor of 10 digits, but 8 is defensible for cards in circulation.

Nothing needs to change. Reply, [posted on 2026-12-04](https://github.com/python-validators/validators/pull/594#issuecomment-7415667904):

> Thanks for the review. We kept 8 as the loosest value we could justify for cards in
> circulation; if the maintainers prefer the 2017 layout, raising it to 10 is one number
> in the code and one test value. (Prepared with the help of an AI assistant.)

## #593 (F-13, IDN labels with an edge hyphen)

Review by a contributor, 2026-12-13, "COMMENTED": confirmed that `-bücher.de` and
`bücher-.de` pass on `master` and are refused on the branch, and that `bü--cher.de` is still
accepted. One observation, explicitly not a reason to hold the pull request: the same name in
its encoded form is still accepted, and decoding the `xn--` labels before the check would
make both agree.

The encoded string given in the review, `xn---bcher-z2a.de`, does not decode to `-bücher`. The
observation holds for the correct encodings: on the branch `xn---bcher-4ya.de` (`-bücher`) and
`xn--bcher--3ya.de` (`bücher-`) are both accepted.

Not answered yet, and the branch is unchanged.

## Who decides

Pushing the follow-up commit and posting the replies are public actions under the group
leader's GitHub account, so they waited for the group leader's decision, which was given
on 2026-12-04; both were done that day.
