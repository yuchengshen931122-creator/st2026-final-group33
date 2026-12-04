## hostname

**Functions under test:** `validators.hostname(value, /, *, skip_ipv6_addr=False, skip_ipv4_addr=False, may_have_port=True, maybe_simple=True, consider_tld=False, private=None, rfc_1034=False, rfc_2782=False)`

**Specification sources:** docstring; RFC 952 (grammar and assumption 1); RFC 1123 §2.1; RFC 1034 §3.1; RFC 1035 §2.3.1, §2.3.3, §2.3.4; RFC 2782; RFC 3986 §3.2.2-3.2.3; RFC 4291 §2.2, §2.5.3; RFC 4193 §3; RFC 6761 §6.4; IANA port registry (RFC 6335).

### Input model
| Characteristic | Partitions |
|---|---|
| Kind of host | simple single label; dotted domain name; IPv4 address; bare IPv6 address; IPv6 address in brackets; none of these (invalid); empty (invalid) |
| Simple label length | 0 (invalid); 1-63; 64 or more (invalid) |
| Simple label characters | letters and digits; interior hyphen(s); hyphen first or last (invalid); any other character (invalid) |
| Letter case | lower; upper (equivalent) |
| Port part | absent; decimal 1-65535; 0 (invalid); above 65535 (invalid); empty after `:` (invalid); not ASCII digits (invalid); two port parts (invalid) |
| Brackets | none; one pair around IPv6 followed by a port; unbalanced or doubled (invalid); around a non-IPv6 host (invalid); empty (invalid) |
| IPv4 shape | 4 octets 0-255; octet above 255 (invalid); 3 or 5 octets (invalid); CIDR suffix (invalid) |
| IPv6 shape | 8 groups, or fewer with one `::`; IPv4-mapped; 7 or 9 groups (invalid); two `::` (invalid); group above ffff (invalid) |
| Trailing dot | none; one; two (invalid) |
| Underscore labels | none; leading `_service._proto` labels |
| Whitespace | none; only, leading, trailing or embedded (invalid) |
| Scope of an IP host | private, loopback or unique local; public |
| Flag `maybe_simple` | True; False (simple host switched off) |
| Flags `skip_ipv4_addr`, `skip_ipv6_addr` | False; True (that address family switched off) |
| Flag `may_have_port` | True; False (port switched off) |
| Flag `private` | None (any address); True (private only); False (public only) |
| Flags `rfc_1034`, `rfc_2782`, `consider_tld` | False; True |

### Equivalence classes
| ID | Class | Expected | Representative value | Covered by upstream? |
|---|---|---|---|---|
| HN-EP-01 | Simple host of letters, digits, interior hyphen; port optional | valid | `this-pc`, `ubuntu-pc:443` | yes (not repeated) |
| HN-EP-02 | Name in upper case (RFC 952; RFC 1035 §2.3.3) | valid | `UBUNTU-PC`, `EXAMPLE.COM` | no |
| HN-EP-03 | Simple host with consecutive interior hyphens (RFC 952 grammar) | valid | `a--b` | no |
| HN-EP-04 | Simple host with a character outside letters, digits, hyphen | invalid | `my_host` | partly (`*`) |
| HN-EP-05 | Dotted domain name; port optional | valid | `example.com:4444` | yes (not repeated) |
| HN-EP-06 | Dotted name with an empty label | invalid | `.example.com`, `example..com` | no |
| HN-EP-07 | IPv4 address without port | valid | `12.12.12.12` | no (only with port) |
| HN-EP-08 | Bare IPv6 address: full, compressed, IPv4-mapped, upper-case hex | valid | `::1`, `::ffff:1.2.3.4` | no (only in brackets) |
| HN-EP-09 | Bare IPv6 address with two `::` | invalid | `1::2::3` | no |
| HN-EP-10 | IPv6 address in brackets with port | valid | `[::1]:22` | yes (not repeated) |
| HN-EP-11 | IPv6 address with port but without brackets | invalid | `dead:beef:0:0:0:0:42:1:5731` | no |
| HN-EP-12 | Unbalanced or doubled brackets | invalid | `[::1:22`, `::1]:22`, `[[::1]]:22` | partly (one case) |
| HN-EP-13 | Brackets around a host that is not IPv6 | invalid | `[127.0.0.1]:80` | no |
| HN-EP-14 | No host in front of the port | invalid | `:80`, `[]:80` | no |
| HN-EP-15 | Port not made of ASCII digits: letters, sign, fraction, hex, non-ASCII digits | invalid | `ubuntu-pc:http` | partly (`-`, `$#`) |
| HN-EP-16 | Colon without a port number | invalid | `ubuntu-pc:` | partly (IPv4 only) |
| HN-EP-17 | Two port parts | invalid | `example.com:80:80` | no |
| HN-EP-18 | IP address with CIDR suffix | invalid | `1.2.3.4/24` | no |
| HN-EP-19 | Other URL parts: scheme, userinfo, path | invalid | `http://example.com` | no |
| HN-EP-20 | Empty string | invalid | `""` | no |
| HN-EP-21 | Blank only, leading, trailing or embedded | invalid | `" example.com"` | partly (trailing `\n`) |
| HN-EP-22 | Trailing dot with `rfc_1034=True`, also with port; the dot stays optional | valid | `example.com.:80` | partly (no port) |
| HN-EP-23 | Trailing dot with `rfc_1034=False` | invalid | `example.com.` | partly (simple only) |
| HN-EP-24 | `_service._proto` labels with `rfc_2782=True` | valid | `_sip._tcp.example.com` | partly (`_example.com`) |
| HN-EP-25 | Underscore labels with `rfc_2782=False` | invalid | `_sip._tcp.example.com` | partly (`ho_st`) |
| HN-EP-26 | Name under an IANA TLD / an unknown TLD with `consider_tld=True` | valid / invalid | `example.com` / `example.flat` | yes (not repeated) |

### Boundary values
| ID | Boundary (source) | Just inside | On / just outside | Expected |
|---|---|---|---|---|
| HN-BV-01 | Simple label min length 1 (RFC 1035 §2.3.1 grammar) | 2: `ab` | on 1: `a`, `a:80`, `a.`; outside 0: see HN-EP-14, HN-EP-20 | valid; valid; invalid |
| HN-BV-02 | Simple label max length 63 (RFC 1035 §2.3.4; RFC 1123 §2.1) | 62 × `a` | on 63: bare, with `:80`, with `.`; outside 64: same three | valid; valid; invalid. 62 and 63 fail: BUG-HOSTNAME-1 |
| HN-BV-03 | Hyphen position in a label (RFC 952; RFC 1123 §2.1) | second and second to last: `a-b` | first `-ab`; last `ab-`, `ab-.`; alone `-` | valid; invalid |
| HN-BV-04 | Port min 1 (0 is reserved in the IANA registry, and an upstream test pins `_example.com:0` as invalid, so rejecting 0 is upstream's stated intent; RFC 3986 `port = *DIGIT` alone would allow it) | 2 | on 1; outside 0 | valid; valid; invalid |
| HN-BV-05 | Port max 65535 (16-bit port field, RFC 9293 §3.1) | 65534 | on 65535; outside 65536 | valid; valid; invalid |
| HN-BV-06 | Number of port digits changes | 9, 10, 9999, 10000 | - | valid |
| HN-BV-07 | IPv4 octet 0-255 (RFC 3986 §3.2.2 `dec-octet`) | - | on `0.0.0.0`, `255.255.255.255`; outside `256.255.255.255`, `255.255.255.256` | valid; invalid |
| HN-BV-08 | IPv4 octet count 4 (RFC 3986 §3.2.2) | - | outside 3: `1.2.3`; 5: `1.2.3.4.5` | invalid |
| HN-BV-09 | IPv6 group count 8 (RFC 4291 §2.2) | - | on `1:2:3:4:5:6:7:8`; outside 7 and 9 groups | valid; invalid |
| HN-BV-10 | IPv6 group max ffff (RFC 4291 §2.2) | - | on `ffff:…:ffff`; outside `10000::1` | valid; invalid |
| HN-BV-11 | At most one trailing dot with `rfc_1034=True` (RFC 1034 §3.1) | 0: `example.com` | on 1: see HN-EP-22; outside 2: `example.com..`, `this-pc..` | valid; valid; invalid |

### Flag interactions
Decision table. Conditions: kind of host, port present, flag setting (flags not named keep their default). Action: verdict.

| ID | Kind of host | Port | Flags | Expected |
|---|---|---|---|---|
| HN-DT-01 | simple | either | `maybe_simple=False` | invalid |
| HN-DT-02 | simple | yes | `skip_ipv4_addr=True, skip_ipv6_addr=True` | valid |
| HN-DT-03 | dotted | no | `maybe_simple=False` and both skip flags | valid |
| HN-DT-04 | IPv4 | either | `skip_ipv4_addr=True` | invalid |
| HN-DT-05 | IPv4 | yes | `maybe_simple=False, skip_ipv6_addr=True` | valid |
| HN-DT-06 | IPv6 | either | `skip_ipv6_addr=True` | invalid |
| HN-DT-07 | IPv6 | either | `maybe_simple=False, skip_ipv4_addr=True` | valid |
| HN-DT-08 | each of the four kinds | yes | `may_have_port=False` | invalid |
| HN-DT-09 | each of the four kinds (the colons of a bare IPv6 address are not a port) | no | `may_have_port=False` | valid |
| HN-DT-10 | simple with trailing dot | no | `rfc_1034=True, maybe_simple=False` | invalid |
| HN-DT-11 | `_sip._tcp.example.com.` | no | `rfc_1034`, `rfc_2782`: T,T / T,F / F,T / F,F | valid / invalid / invalid / invalid |
| HN-DT-12 | IPv4, IPv6 | either | `consider_tld=True` | valid (an address has no TLD) |
| HN-DT-13 | dotted with trailing dot | no | `consider_tld=True, rfc_1034=True` | `example.com.` valid; `example.invalid.` invalid (RFC 6761 §6.4) |
| HN-DT-14 | IPv4, private or loopback | either | `private=True` / `False` | valid / invalid |
| HN-DT-15 | IPv4, public | either | `private=True` / `False` | invalid / valid |
| HN-DT-16 | simple, dotted | either | `private=True` or `False` | valid (the flag is for IP addresses only) |
| HN-DT-17 | IPv6, loopback or unique local | either | `private=True` / `False` | valid / invalid (BUG-HOSTNAME-4) |
| HN-DT-18 | IPv6, global unicast | either | `private=True` / `False` | invalid (BUG-HOSTNAME-4) / valid |

### Property-based tests
| ID | Property | Oracle |
|---|---|---|
| HN-PB-01 | `host:n` with 0 ≤ n ≤ 10^9, for one host of each kind, is valid iff 1 ≤ n ≤ 65535; always invalid with `may_have_port=False` | integer comparison |
| HN-PB-02 | Four numbers 0-300 joined by dots, also followed by `:8080`, are valid iff they form an IPv4 address; always invalid with `skip_ipv4_addr=True` | `ipaddress.IPv4Address` |
| HN-PB-03 | Every IPv6 address, compressed or exploded, bare or as `[addr]:port`, is valid; always invalid with `skip_ipv6_addr=True` | `ipaddress.IPv6Address` through `st.ip_addresses(v=6)` |
| HN-PB-04 | A label of 1-32 letters, digits and hyphens (not all digits) is valid iff no hyphen starts or ends it; same verdict in upper case. Length stays far below 63 so that boundary is isolated in HN-BV-02 | predicate written by hand from the RFC 952 grammar |
| HN-PB-05 | One blank (space, `\t`, `\n`, `\r`, `\v`, `\f`) inserted at any position of a valid value makes it invalid | constant verdict: "no blank or space characters are permitted" (RFC 952) |

### Findings
| ID | Input | Specified (reference) | Actual | Test |
|---|---|---|---|---|
| BUG-HOSTNAME-1 | `hostname("a" * 63)` | valid: a label has 63 octets or less (RFC 1035 §2.3.4); host names of up to 63 characters MUST be handled (RFC 1123 §2.1) | `ValidationError` for 62 and 63 characters (61 is the longest accepted), although `hostname("a" * 63 + ".com")` is `True` | `test_returns_true_on_simple_hostname_of_62_or_63_characters` |
| BUG-HOSTNAME-2 | `hostname("[[::1]]:22")`, `hostname("::1]:22")` | invalid: `IP-literal = "[" ( IPv6address / IPvFuture ) "]"`, exactly one balanced pair (RFC 3986 §3.2.2) | `True` | `test_returns_failed_validation_on_unbalanced_brackets` |
| BUG-HOSTNAME-3 | `hostname("[127.0.0.1]:80")`, `hostname("[example.com]:80")` | invalid: brackets enclose IPv6 literals only (RFC 3986 §3.2.2) and are not host name characters (RFC 952; RFC 1123 §2.1) | `True` | `test_returns_failed_validation_on_brackets_around_non_ipv6_host` |
| BUG-HOSTNAME-4 | `hostname("::1", private=False)`, `hostname("2001:4860:4860::8888", private=True)` | invalid: docstring "Embedded IP address is public if `False`, private/local if `True`"; `::1` is loopback (RFC 4291 §2.5.3), `fc00::/7` is unique local (RFC 4193 §3) | `True`: `private` only reaches the IPv4 check | `test_returns_failed_validation_on_ipv6_address_contradicting_private_flag` |

### Open questions
- Port with leading zeros (`host:080`): `port = *DIGIT` (RFC 3986 §3.2.3) allows it, the docstring is silent, it is rejected today. The same grammar allows an empty port, which upstream tests reject (followed in HN-EP-16).
- IPv6 address in brackets without port (`[::1]`): the host form of RFC 3986 §3.2.2, but the docstring only shows bare or bracketed with port; rejected today.
- All-numeric single label (`123`, `2130706433`): accepted as a simple host, while RFC 1123 §2.1 expects the highest-level label to be alphabetic. Left out of HN-PB-04.
- One-character names (`a`): not allowed by RFC 952, allowed by the RFC 1035 §2.3.1 grammar and common in DNS; HN-BV-01 follows RFC 1035.
- `consider_tld=True` with a simple host (`this-pc`): accepted although there is no TLD to check.
- Single underscore label (`_http`) with `rfc_2782=True`: rejected; RFC 2782 only defines `_Service._Proto.Name`.
- IPv4 address with trailing dot and `rfc_1034=True` (`1.2.3.4.`), and IPv6 zone id (`fe80::1%eth0`): neither is described by the docstring.
