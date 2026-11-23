**Title:** email: the standard IPv6 address literal `[IPv6:...]` is rejected

### Describe the bug

```python
>>> from validators import email
>>> email("user@[2001:db8::1]", ipv6_address=True)        # without the tag
True
>>> email("user@[IPv6:2001:db8::1]", ipv6_address=True)   # the form RFC 5321 defines
ValidationError(func=email, args={'value': 'user@[IPv6:2001:db8::1]', 'ipv6_address': True})
```

### Expected

`True` for the tagged form. RFC 5321 section 4.1.3:

```
address-literal      = "[" ( IPv4-address-literal / IPv6-address-literal / General-address-literal ) "]"
IPv6-address-literal = "IPv6:" IPv6-addr
```

An IPv4 literal has no tag, an IPv6 literal carries the tag `IPv6:`. The untagged form
that is accepted today is not in the grammar, but mail software commonly tolerates it,
so we suggest accepting both.

### Cause

The text between the brackets is handed to `ipv6()` unchanged, and `IPv6:2001:db8::1`
is not an IPv6 address.

### Suggested fix

With `ipv6_address=True`, strip one leading `IPv6:` (case-insensitive) from the bracket
content before the address check. We can open a pull request with tests.

### Environment

validators 0.36.0 (`master` at 22786cc), Python 3.13.

---
Found while writing specification-based tests for a university software-testing course
project (NYCU). The analysis and this text were prepared with the help of an AI assistant
(Claude Code).
