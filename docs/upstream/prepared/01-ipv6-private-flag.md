# Apply the private flag to IPv6 hosts in hostname() and url()

Finding F-09 · local branch `ipv6-private-flag` · patch: [01-ipv6-private-flag.patch](01-ipv6-private-flag.patch) · opened as [#592](https://github.com/python-validators/validators/pull/592) on 2026-11-24

The text below is the pull-request description.

---

`hostname()` and `url()` document `private` as "Embedded IP address is public if `False`, private/local if `True`", but the flag is only passed to `ipv4()`. Every IPv6 literal passes, whatever its value: `url("http://[::1]/", private=False)`, `url("http://[::ffff:127.0.0.1]/", private=False)` and `url("http://[fd00::1]/", private=False)` are all `True`, while `url("http://127.0.0.1/", private=False)` is rejected. Code that uses `private=False` to keep requests away from internal hosts can be bypassed with an IPv6 literal (discussion #591).

This is the single pull request asked for when #451, #452 and #453 were closed. The existing semantics are kept: `_check_private_ip()` and the IPv4 behaviour are not touched. `ipv6()` gets a `private` parameter that uses the IPv6 counterparts of the ranges the IPv4 check already treats as private: unspecified (`::`), loopback (`::1`), unique local (`fc00::/7`), link-local (`fe80::/10`), site-local (`fec0::/10`) and multicast (`ff00::/8`). An IPv4-mapped address (`::ffff:a.b.c.d`) is judged by the IPv4 address it embeds, with the existing function. `hostname()` passes the flag on, and `url()` follows through `hostname()`.

One behaviour change besides the fix itself: with `private=True`, a public IPv6 host is now rejected, as a public IPv4 host already is. With the default `private=None` nothing changes.

The added tests (45 cases: both directions of the flag for `ipv6()`, `hostname()` and `url()`, range boundaries, zone identifiers, CIDR notation, IPv4-mapped addresses) include 42 that fail on master. The full suite including doctests passes on Python 3.13 (1,619 passed); Ruff lint and format, Pyright and Bandit report nothing. Other Python versions are left to CI. The branch merges cleanly with the open #535, #537, #544, #579 and #588.

Left out on purpose: other ways of embedding an IPv4 address in an IPv6 one (6to4 `2002::/16`, NAT64 `64:ff9b::/96`). They can be added to the list if you want them treated as private.

Found while writing specification-based tests for a university software-testing course project (NYCU). Prepared with AI assistance; reproduced and tested locally.
