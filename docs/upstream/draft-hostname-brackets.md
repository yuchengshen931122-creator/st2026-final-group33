**Title:** hostname: brackets are stripped from any host, and in any number

### Describe the bug

When a value contains `]:`, `hostname()` removes the brackets with
`host_seg.lstrip("[").rstrip("]")` and then accepts whatever kind of host is left. This
is the same pattern as in #583 (`email`), in `_port_validator()` of `hostname.py`.

```python
>>> from validators import hostname
>>> hostname("[::1]:22")                 # the one valid form
True
>>> hostname("[[::1]]:22")               # doubled brackets
True
>>> hostname("::1]:22")                  # unbalanced
True
>>> hostname("[127.0.0.1]:80")           # brackets around an IPv4 address
True
>>> hostname("[example.com]:80")         # brackets around a name
True
```

### Expected

`ValidationError` for the last four. RFC 3986 section 3.2.2:
`IP-literal = "[" ( IPv6address / IPvFuture ) "]"`. Brackets enclose IPv6 (or IPvFuture)
literals only, exactly one pair, and they are not host name characters (RFC 952,
RFC 1123 section 2.1).

### Suggested fix

Accept the bracket form only when the value starts with exactly one `[`, and validate
what is inside as an IPv6 address only. We can open a pull request with tests; it would
build on #586.

### Environment

validators 0.36.0 (`master` at 22786cc), Python 3.13.

---
Found while writing specification-based tests for a university software-testing course
project (NYCU). The analysis and this text were prepared with the help of an AI assistant
(Claude Code).
