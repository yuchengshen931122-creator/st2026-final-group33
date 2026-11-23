**Title:** hostname: a single-label host name of 62 or 63 characters is rejected

### Describe the bug

```python
>>> from validators import hostname, url, email
>>> hostname("a" * 61)
True
>>> hostname("a" * 63)
ValidationError(func=hostname, args={'value': 'aaa...'})
>>> hostname("a" * 63 + ".com")        # the same label inside a dotted name is fine
True
>>> url("http://" + "a" * 63 + "/", simple_host=True)
ValidationError(...)
>>> email("user@" + "a" * 63, simple_host=True)
ValidationError(...)
```

### Expected

`True` for 62 and 63 characters. RFC 1035 section 2.3.4 limits a label to 63 octets, and
RFC 1123 section 2.1 says host software must handle names of up to 63 characters.

### Cause

`_simple_hostname_regex()` in `hostname.py`:

```python
# {0,59} because two characters are already matched at
# the beginning and at the end, making the range {1, 61}
r"^(?!-)[a-z0-9](?:[a-z0-9-]{0,59}[a-z0-9])?(?<!-)$"
```

The comment gives 61 as the intended maximum; the limit in the RFCs is 63, which needs
`{0,61}`.

### Suggested fix

`{0,59}` → `{0,61}` and the comment adjusted. We can open a pull request with boundary
tests for 61, 62, 63 and 64 characters.

### Environment

validators 0.36.0 (`master` at 22786cc), Python 3.13.

---
Found while writing specification-based tests for a university software-testing course
project (NYCU). The analysis and this text were prepared with the help of an AI assistant
(Claude Code).
