Hello, and thank you for maintaining `validators`.

While writing specification-based tests for a university software-testing course project (NYCU, Taiwan), we noticed that the `private` flag of `hostname()` and `url()` only takes effect for IPv4 hosts. We are raising it in this category because `SECURITY.md` points here, and because code that relies on `private=False` to keep requests away from internal hosts is affected.

### What the documentation says

`hostname()` and `url()`:

> private: Embedded IP address is public if `False`, private/local if `True`.

### What happens (0.36.0, `master` at 22786cc, Python 3.13)

```python
>>> from validators import hostname, url
>>> url("http://127.0.0.1/", private=False)             # IPv4 loopback: rejected, as documented
ValidationError(func=url, args={'value': 'http://127.0.0.1/', 'private': False})
>>> url("http://[::1]/", private=False)                 # IPv6 loopback
True
>>> url("http://[::ffff:127.0.0.1]/", private=False)    # IPv4-mapped loopback
True
>>> url("http://[::ffff:169.254.169.254]/", private=False)  # IPv4-mapped link-local
True
>>> url("http://[fd00::1]/", private=False)             # unique local address (RFC 4193)
True
>>> hostname("[::1]:8080", private=False)
True
>>> url("http://[2001:4860:4860::8888]/", private=True)  # a global address also passes private=True
True
```

### Cause

In `hostname()` the flag is passed on to `ipv4(..., private=private)` only. `ipv6()` has no `private` parameter, so every syntactically valid IPv6 host is accepted whatever the flag says.

### Why it may matter

An application that calls `url(user_input, private=False)` before fetching the URL, as a simple guard against server-side request forgery, can be bypassed with an IPv6 literal such as `http://[::1]/` or `http://[::ffff:169.254.169.254]/`.

### Possible directions

1. Give `ipv6()` a `private` parameter based on the properties of `ipaddress.IPv6Address` (`is_private`, `is_loopback`, `is_link_local`, and `ipv4_mapped` for mapped addresses), and pass it on from `hostname()`; or
2. if IPv6 is meant to be out of scope for the flag, say so in the docstrings, so that nobody relies on it for IPv6 hosts.

We are happy to open a pull request with tests for whichever direction you prefer.

---
Found with a decision table over "kind of host × `private`" while designing tests from the docstrings. The behaviour above was reproduced against the commit named; the analysis and this text were prepared with the help of an AI assistant (Claude Code).
