## url

**Functions under test:** `validators.url(value, /, *, skip_ipv6_addr=False, skip_ipv4_addr=False, may_have_port=True, simple_host=False, strict_query=True, consider_tld=False, private=None, rfc_1034=False, rfc_2782=False, validate_scheme=<13 default schemes>)`
**Specification sources:** docstring of `url` (flags, defaults, the `scheme://username:password@hostname:port/path?query#fragment` diagram); RFC 3986 sections 2.1 (pct-encoded), 3.1 (scheme), 3.2.1 (userinfo), 3.2.2 (host, IP-literal, dec-octet, h16), 3.2.3 (port), 3.3 (pchar), 3.4 (query), 3.5 (fragment), 6.2.3 (empty port) and Appendix A; RFC 9110 section 4.2.1 (http needs `//` and a non-empty host); RFC 1034 section 3.5, RFC 1035 section 2.3.4 and RFC 1123 section 2.1 (host name syntax, label <= 63, name <= 253 characters, alphabetic top label); RFC 1918 section 3 (private blocks); RFC 6335 section 6 (16-bit port numbers); RFC 8089 section 2 (file URIs).

### Input model
| Characteristic | Partitions |
|---|---|
| Scheme | one of the 13 default schemes; the same in upper/mixed case; other well-formed scheme (invalid); empty, malformed or without `//` (invalid); decided by a custom `validate_scheme` |
| User information | absent; user; user:password; empty parts; percent-encoded; two or more colons; excluded character (invalid); second `@` (invalid); present without host (invalid) |
| Host kind | domain; single-label name; IPv4 dotted quad; bracketed IPv6; IPv6 without or with broken brackets (invalid); bracketed non-IPv6 (invalid); IPv4 look-alike (invalid); empty (invalid) |
| Host length | label 1..63, > 63 (invalid); whole name <= 253, > 253 (invalid) |
| Port | absent; 1..65535; empty; 0 (open question); > 65535 (invalid); not ASCII digits (invalid); second `:` (invalid) |
| Path | empty; pchar segments; percent-encoded octets; malformed percent-encoding (invalid); excluded ASCII (invalid) |
| Query | absent; empty; `key=value` fields joined by `&` or `;`; field without `=` (invalid only under `strict_query`); excluded ASCII (invalid) |
| Fragment | absent; empty; pchar, `/`, `?`; excluded ASCII (invalid) |
| Whitespace / control | none; leading; trailing; inside a component (all invalid) |
| Whole value | non-empty; empty string (invalid) |
| Host flags | `simple_host`, `skip_ipv4_addr`, `skip_ipv6_addr`, `may_have_port`, `consider_tld`, `rfc_1034`, `rfc_2782` on/off; `private` None/True/False |

### Equivalence classes
| ID | Class | Expected | Representative value | Covered by upstream? |
|---|---|---|---|---|
| URL-EP-01 | default scheme other than http, https, ftp, file (9 schemes) | valid | `ssh://example.com/resource` | no |
| URL-EP-02 | default scheme in upper case (RFC 3986 3.1) | valid | `HTTP://EXAMPLE.COM/` | no |
| URL-EP-03 | well-formed scheme outside the default set | invalid | `javascript://example.com/` | partly (`rdar`, `htp`, `h`) |
| URL-EP-04 | scheme empty, starting with a digit, or not followed by `//` (RFC 3986 3.1, RFC 9110 4.2.1) | invalid | `http:example.com` | partly (`//a`, `foo.com`) |
| URL-EP-05 | scheme accepted by a custom `validate_scheme` | valid | `ws://example.com/chat` | no |
| URL-EP-06 | default scheme rejected by a custom `validate_scheme` | invalid | `http://example.com/chat` | no |
| URL-EP-07 | empty userinfo or empty password before `@` (RFC 3986 3.2.1) | valid | `http://user:@example.com/` | no |
| URL-EP-08 | percent-encoded delimiter in user or password | valid | `http://us%40er@example.com/` | partly |
| URL-EP-09 | userinfo with two or more colons and a percent-encoded octet | valid (BUG-URL-5) | `http://a:b:c%20d@example.com/` | no |
| URL-EP-10 | second unencoded `@` in the authority | invalid | `http://a@b@example.com/` | no |
| URL-EP-11 | ASCII excluded from userinfo: `"`, `\`, `<`, `^` | invalid (`<`, `^`, `"` in password: BUG-URL-4) | `http://us<er@example.com/` | no |
| URL-EP-12 | userinfo present but host empty (RFC 9110 4.2.1) | invalid | `http://user@:8080/` | no |
| URL-EP-13 | bracketed IPv6 literal: `::1`, `::`, with userinfo and port | valid | `http://[::1]` | partly |
| URL-EP-14 | IPv6 without brackets, without the opening bracket, or followed by text | invalid | `http://::1/` | partly |
| URL-EP-15 | bracket content that is not an IPv6 address (RFC 3986 3.2.2) | invalid (zone text: BUG-URL-6) | `http://[192.0.2.1]/` | no |
| URL-EP-16 | IPv4 look-alike with a leading-zero or hexadecimal octet (`dec-octet`; numeric top label) | invalid | `http://192.0.2.01/` | no |
| URL-EP-17 | backslash in place of a slash | invalid | `http:\\example.com` | no |
| URL-EP-18 | port not made of ASCII digits (RFC 3986 3.2.3) | invalid | `http://example.com:-80/` | no |
| URL-EP-19 | second port delimiter | invalid | `http://example.com:80:80/` | partly (unbracketed IPv6) |
| URL-EP-20 | empty port (RFC 3986 3.2.3, 6.2.3) | valid (BUG-URL-1) | `http://example.com:/` | no |
| URL-EP-21 | port followed directly by query or fragment | valid | `http://example.com:8080#top` | no |
| URL-EP-22 | path of unreserved, sub-delims, `:`, `@`, empty segment (RFC 3986 3.3) | valid | `http://example.com/a:b@c//d` | partly |
| URL-EP-23 | percent-encoded octets in the path, upper or lower hex | valid | `http://example.com/%e4%b8%ad` | partly |
| URL-EP-24 | `%` not followed by two hex digits, in path, query or fragment (RFC 3986 2.1) | invalid (BUG-URL-2) | `http://example.com/%zz` | no |
| URL-EP-25 | ASCII excluded from the path: `"`, `<`, `\`, `^`, `[` | invalid | `http://example.com/a<b` | partly (`">`) |
| URL-EP-26 | `key=value` fields joined by `&` or `;`, empty value, `/` and `?` in a value | valid | `http://example.com/?a=1;b=2` | partly |
| URL-EP-27 | empty query, empty fragment | valid | `http://example.com/?` | no |
| URL-EP-28 | query field without `=` | invalid if `strict_query` (docstring and `parse_qs(strict_parsing=True)`; RFC 3986 3.4 allows the field, so the strict verdict is implementation-defined), else valid | `http://example.com/?a=1;flag` | partly (strict side only) |
| URL-EP-29 | ASCII excluded from the query: `<`, `>`, `"` (RFC 3986 3.4) | invalid (BUG-URL-3) | `http://example.com/?a=<b>` | no |
| URL-EP-30 | fragment of pchar, `/`, `?`; fragment right after the host (RFC 3986 3.5) | valid | `http://example.com#top` | partly |
| URL-EP-31 | ASCII excluded from the fragment: `"`, `<`, `\`, `^`, `[` | invalid | `http://example.com/#a<b` | no |
| URL-EP-32 | leading or trailing whitespace, space in userinfo, space in a lenient query | invalid | `http://example.com\n` | partly (inner space, control characters) |
| URL-EP-33 | empty string | invalid | `""` | no |
| URL-EP-34 | file URL naming a remote host (RFC 8089 2, `file-auth = "localhost" / host`) | valid | `file://example.com/share/readme.txt` | no |
| URL-EP-35 | file URL without `path-absolute` (RFC 8089 2) | invalid (BUG-URL-9) | `file:` | no |

### Boundary values
| ID | Boundary (source) | Just inside | On / just outside | Expected |
|---|---|---|---|---|
| URL-BV-01 | lowest usable port (RFC 6335 6) | `:1` | `:0` not asserted, see Open questions | `:1` valid |
| URL-BV-02 | highest port 65535 (16-bit, RFC 6335 6) | `:65535` on domain and IPv6 | `:65536` | valid / invalid |
| URL-BV-03 | IPv4 octet <= 255 (RFC 3986 3.2.2 `dec-octet`) | `255.255.255.255` | `256.0.2.1`, `192.0.2.256` | valid / invalid |
| URL-BV-04 | IPv6 address has 8 groups (RFC 3986 3.2.2) | 8 groups (upstream) | `[1:2:3:4:5:6:7]`, `[1:2:3:4:5:6:7:8:9]` | valid / invalid |
| URL-BV-05 | IPv6 group <= 4 hex digits (`h16 = 1*4HEXDIG`) | 4 digits (upstream) | `[00000::1]` | valid / invalid |
| URL-BV-06 | domain label <= 63 (RFC 1035 2.3.4) | 63-character label `.com` | 64-character label `.com` | valid / invalid |
| URL-BV-07 | host name <= 253 characters (RFC 1035 2.3.4, 255 octets on the wire); the "above" cases of URL-BV-06 and URL-BV-07 share a test with URL-BV-08 and run with `simple_host=True`, which gives the same verdict as no flag | 253 characters | 254 characters | valid / invalid |
| URL-BV-08 | single label <= 63 with `simple_host=True` (RFC 1034 3.5) | 63 characters (BUG-URL-8) | 64 characters | valid / invalid |
| URL-BV-09 | edges of 172.16.0.0/12 under `private` (RFC 1918 3) | `172.16.0.0`, `172.31.255.255` | `172.15.255.255`, `172.32.0.0` | private / public |

### Flag interactions
| ID | Host in the URL | Flag setting | Expected |
|---|---|---|---|
| URL-DT-01 | single-label name, with or without port | `simple_host` False / True | invalid / valid |
| URL-DT-02 | single label with leading hyphen or underscore | `simple_host=True` | invalid |
| URL-DT-03 | IPv4 | `skip_ipv4_addr=True` | invalid |
| URL-DT-04 | IPv4 | `skip_ipv6_addr=True` | valid |
| URL-DT-05 | IPv6 literal, with or without port | `skip_ipv6_addr=True` | invalid |
| URL-DT-06 | IPv6 literal | `skip_ipv4_addr=True` | valid |
| URL-DT-07 | domain | both skip flags True | valid |
| URL-DT-08 | domain or IPv6 literal followed by a port | `may_have_port=False` | invalid |
| URL-DT-09 | no port; colons only in userinfo, path or IPv6 literal | `may_have_port=False` | valid |
| URL-DT-10 | public IPv4 | `private` True / False | invalid / valid |
| URL-DT-11 | domain | `private` True / False | valid (flag is "only for ip-addresses") |
| URL-DT-12 | IPv6 loopback; global IPv6 | `private=False`; `private=True` | invalid (BUG-URL-7) |
| URL-DT-13 | trailing dot on domain, domain with port, single label | `rfc_1034=True` | valid |
| URL-DT-14 | two trailing dots; single label with trailing dot | `rfc_1034=True`; `rfc_1034=False` | invalid |
| URL-DT-15 | `_service._proto` labels | `rfc_2782` True / False | valid / invalid |
| URL-DT-16 | IPv4 | `consider_tld=True` | valid (no TLD to restrict) |
| URL-DT-17 | domain with upper-case IANA TLD | `consider_tld=True` | valid |

### Property-based tests
| ID | Property | Oracle |
|---|---|---|
| URL-PB-01 | a port on a domain, IPv4 or IPv6 host is valid iff 1 <= port <= 65535 | integer comparison (RFC 6335 6) |
| URL-PB-02 | every IPv4 address is a valid host, and invalid under `skip_ipv4_addr` | `ipaddress.IPv4Address` text form |
| URL-PB-03 | every IPv6 address is valid in brackets (compressed, exploded with port), invalid bare or under `skip_ipv6_addr` | `ipaddress.IPv6Address` text forms |
| URL-PB-04 | every address of 10/8, 172.16/12, 192.168/16 passes `private=True` and fails `private=False` | `ipaddress` networks (RFC 1918 3) |
| URL-PB-05 | every global unicast IPv4 address passes `private=False` and fails `private=True` | `IPv4Address.is_global` |
| URL-PB-06 | any text percent-encoded with `quote(text, safe="")` is a valid path | `urllib.parse.quote` |
| URL-PB-07 | any mapping serialised with `urlencode` is a valid query, strict or lenient | `urllib.parse.urlencode` |
| URL-PB-08 | any string over unreserved, sub-delims and `:` is valid userinfo | RFC 3986 3.2.1 grammar (generator) |
| URL-PB-09 | inserting one whitespace character at any index of a valid URL makes it invalid | RFC 3986 Appendix A (no rule admits whitespace) |
| URL-PB-10 | a default scheme is valid in any mix of upper and lower case | RFC 3986 3.1 |

### Findings
| ID | Input | Specified (reference) | Actual | Test |
|---|---|---|---|---|
| BUG-URL-1 | `url("http://example.com:/")` | valid: `port = *DIGIT` (RFC 3986 3.2.3); 6.2.3 lists this URI as equivalent to `http://example.com` | `ValidationError` | `test_returns_true_on_empty_port` |
| BUG-URL-2 | `url("http://example.com/%zz")` | invalid: `pct-encoded = "%" HEXDIG HEXDIG` (RFC 3986 2.1) | `True`, also in query and fragment | `test_returns_failed_validation_on_malformed_percent_encoding` |
| BUG-URL-3 | `url("http://example.com/?a=<b>")` | invalid: `query = *( pchar / "/" / "?" )` (RFC 3986 3.4) | `True`; the same characters are rejected in path and fragment | `test_returns_failed_validation_on_excluded_query_character` |
| BUG-URL-4 | `url("http://us<er@example.com/")` | invalid: `userinfo = *( unreserved / pct-encoded / sub-delims / ":" )` (RFC 3986 3.2.1) | `True` | `test_returns_failed_validation_on_excluded_userinfo_character` |
| BUG-URL-5 | `url("http://a:b:c%20d@example.com/")` | valid: same rule; `http://a:c%20d@example.com/` is accepted | `ValidationError` | `test_returns_true_on_percent_encoded_userinfo_with_colons` |
| BUG-URL-6 | `url("http://[::1%<x>]/")` | invalid: `IP-literal = "[" ( IPv6address / IPvFuture ) "]"` (RFC 3986 3.2.2) | `True` | `test_returns_failed_validation_on_excluded_character_in_ip_literal` |
| BUG-URL-7 | `url("http://[::1]/", private=False)` | invalid: docstring, "Embedded IP address is public if `False`, private/local if `True`" | `True`; the flag only reaches IPv4 hosts | `test_returns_failed_validation_on_ipv6_host_against_private_flag` |
| BUG-URL-8 | `url("http://" + "a" * 63 + "/", simple_host=True)` | valid: labels are 63 characters or less (RFC 1034 3.5, RFC 1035 2.3.4) | `ValidationError`; limit is 61 (cause lies in `hostname`) | `test_returns_true_on_simple_host_at_label_length_limit` |
| BUG-URL-9 | `url("file:")`, `url("file://")` | invalid: `file-hier-part = ( "//" auth-path ) / local-path`, both need `path-absolute` (RFC 8089 2) | `True` | `test_returns_failed_validation_on_file_url_without_path` |

### Open questions
- Userinfo in an `http` or `https` URL (URL-EP-07): RFC 3986 3.2.1 allows it, but RFC 9110 4.2.4 deprecates it and says a recipient "SHOULD parse for userinfo and treat its presence as an error". The tests follow RFC 3986 and the docstring.
- Port `0` and ports with leading zeros (`:080`): `port = *DIGIT` admits both, the IANA registry marks 0 as reserved, the implementation rejects both. `url()` leaves the port to `hostname()`, whose design asserts that 0 is invalid on upstream's stated intent (HN-BV-04); it is not asserted a second time here. Leading zeros are not asserted.
- `#` inside a fragment (`/#a#b`) is excluded by RFC 3986 3.5 but accepted on purpose (upstream issue 403). Not asserted.
- `IPvFuture` literals (`[v1.fe80::a+en1]`) are valid in RFC 3986 3.2.2 but rejected, while zone identifiers (`[fe80::1%25eth0]`, RFC 6874, obsoleted by RFC 9844 in 2025) are accepted; the docstring mentions neither.
- Non-ASCII characters are accepted in host, path and query (IRI style, RFC 3987) but rejected in a fragment; the docstring does not say whether IRIs are in scope.
- With `simple_host=True`, `consider_tld=True` still accepts `http://localhost`, and an all-digit host (`http://2130706433/`) is accepted although RFC 1123 2.1 expects an alphabetic top label.
- `file://LOCALHOST/x` is rejected while `file://localhost/x` is accepted, and `file://localhost` without a path is accepted (invalid in RFC 8089, valid for WHATWG). `strict_query` inherits `parse_qs` rules such as rejecting `?a=1&`; no standard defines them.
