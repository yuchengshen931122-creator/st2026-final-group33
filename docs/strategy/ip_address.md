## ip_address

**Functions under test:** `validators.ipv4(value, /, *, cidr=True, strict=False, private=None, host_bit=True)`, `validators.ipv6(value, /, *, cidr=True, strict=False, host_bit=True)`
**Specification sources:** docstrings; RFC 791 and RFC 3986 section 3.2.2 (dotted decimal, `dec-octet`, `IPv4address` and `IPv6address` ABNF); RFC 4632 section 3.1 (CIDR prefix 0-32); RFC 4291 sections 2.2 and 2.3, RFC 5952 section 4 (IPv6 text forms, prefix 0-128); RFC 1918 section 3; RFC 3927; RFC 1122 section 3.2.1.3; RFC 5771 section 4, RFC 2365 section 6.1, RFC 1112 section 4; RFC 4007 section 11; standard library `ipaddress` as oracle.

### Input model
| Characteristic | Partitions |
|---|---|
| ipv4: number of dot-separated fields | 4; fewer (invalid); more (invalid) |
| ipv4: content of a field | decimal 0-255 without leading zero; >255 (invalid); leading zero (invalid); empty (invalid); signed (invalid); hex or letters (invalid); non-ASCII digit (invalid) |
| whole string | address only; empty (invalid); with whitespace (invalid); other notation such as integer or `127.1` (invalid) |
| part after `/` | absent; decimal 0..max; above max (invalid); signed, empty or non-decimal (invalid); repeated `/` (invalid); dotted netmask or hostmask (invalid, not CIDR) |
| flag `cidr` | True (prefix allowed); False (prefix forbidden) |
| flag `strict` | False; True (prefix required) |
| flag `host_bit` x host bits of the value | True (anything); False with host bits clear; False with host bits set (invalid) |
| flag `private` x address class | None (no constraint); True or False x {RFC 1918 10/8, 172.16/12, 192.168/16; link-local; loopback; 0.0.0.0; link/local-scope multicast; class E; broadcast; public} |
| ipv6: number of groups | 8 without `::`; 1-7 with one `::`; too few or too many (invalid) |
| ipv6: use of `::` | none; once; twice or `:::` (invalid) |
| ipv6: content of a group | 1-4 hex digits, any case; 5+ digits (invalid); empty (invalid); non-hex (invalid) |
| ipv6: dotted-decimal tail | absent; valid, last, replacing two groups; malformed (invalid); not last (invalid) |
| ipv6: zone id | absent; `%` with empty or repeated zone (invalid); well-formed zone (open question) |

### Equivalence classes
| ID | Class | Expected | Representative value | Covered by upstream? |
|---|---|---|---|---|
| IP-EP-01 | ipv4: four decimal octets 0-255 | valid | `123.5.77.88` | yes (edges in IP-BV-01..03, IP-PB-01/02) |
| IP-EP-02 | ipv4: empty octet (dot at start, middle or end) | invalid | `1..3.4` | no |
| IP-EP-03 | ipv4: octet with a leading zero (docstring) | invalid | `01.2.3.4` | partly (`0127.0.0.1`) |
| IP-EP-04 | ipv4: signed octet | invalid | `+1.2.3.4` | no |
| IP-EP-05 | ipv4: non-decimal octet | invalid | `0x7f.0.0.1` | partly (`abc.0.0.1`) |
| IP-EP-06 | ipv4: non-ASCII decimal digit | invalid | `１.1.1.1` (first digit is U+FF11, fullwidth one) | no |
| IP-EP-07 | ipv4: leading, trailing or only whitespace, newline | invalid | `1.2.3.4\n` | no |
| IP-EP-08 | empty string (ipv4 and ipv6) | invalid | `""` | no |
| IP-EP-09 | ipv4: not a dotted quad (integer, `inet_aton` shorthand) | invalid | `2130706433`, `127.1` | no |
| IP-EP-10 | ipv4: `/` with empty prefix or empty address | invalid | `1.1.1.1/`, `/24` | no |
| IP-EP-11 | ipv4: prefix is not an unsigned decimal | invalid | `1.1.1.1/a`, `/+24`, `/ 24` | partly (`/-1`) |
| IP-EP-12 | ipv4: more than one `/` | invalid | `1.1.1.1/24/24` | no |
| IP-EP-13 | ipv4: dotted netmask or hostmask after `/` (not CIDR notation) | invalid | `192.168.1.0/255.255.255.0` | no (BUG-IP-1) |
| IP-EP-14 | private: interior of 172.16.0.0/12 | private | `172.20.10.5` | no |
| IP-EP-15 | private: CIDR block lying inside one class | follows the class | `10.0.0.0/8`, `8.8.8.0/24` | no |
| IP-EP-16 | private: public address sharing digits with a private prefix | public | `100.0.0.1`, `172.160.0.1`, `193.168.0.1` | no |
| IP-EP-17 | private set, value syntactically invalid | invalid for True and False | `10.0.0.256`, `256.1.1.1` | no |
| IP-EP-18 | ipv6: full, `::`-compressed and dotted-tail forms | valid | `abcd:ef::42:1` | yes (IP-PB-07) |
| IP-EP-19 | ipv6: upper or mixed case hex (RFC 5952 section 4: must be accepted) | valid | `2001:DB8::AbCd` | no |
| IP-EP-20 | ipv6: non-hex or non-ASCII character in a group | invalid | `2001:db8::12g4`, `::１` | no |
| IP-EP-21 | ipv6: three consecutive colons | invalid | `1:::2` | no |
| IP-EP-22 | ipv6: single colon at the start or end | invalid | `1:2:3:4:5:6:7:` | partly (`1111:`, `:8888`) |
| IP-EP-23 | ipv6: dotted quad not in the last position | invalid | `1.2.3.4::`, `::1.2.3.4:1` | no |
| IP-EP-24 | ipv6: malformed dotted tail | invalid | `::ffff:256.0.0.1`, `::ffff:1.2.3` | no |
| IP-EP-25 | ipv6: whitespace or newline around the address | invalid | ` ::1`, `::1\n` | no |
| IP-EP-26 | ipv6: `%` with an empty or repeated zone id | invalid | `fe80::1%` | no |
| IP-EP-27 | ipv6: URI bracket form | invalid | `[::1]` | no |
| IP-EP-28 | ipv6: malformed prefix (empty, non-decimal, repeated, mask) or empty address before the prefix (`/64`, the IPv6 counterpart of IP-EP-10) | invalid | `::1/`, `::1/a`, `::1/64/64`, `::1/ffff::` | partly (negative only) |

### Boundary values
| ID | Boundary (source) | Just inside | On / just outside | Expected |
|---|---|---|---|---|
| IP-BV-01 | octet minimum 0 (RFC 3986 section 3.2.2) | `0.0.0.0` | `-1.0.0.0`, `0.0.0.-1` | valid / invalid |
| IP-BV-02 | octet maximum 255 | `255.255.255.255` | `256.0.0.0`, `0.0.0.256` | valid / invalid |
| IP-BV-03 | octet length 1-3 digits; `dec-octet` seams 9/10, 99/100, 199/200, 249/250 | `9.10.99.100`, `199.200.249.250` | `1000.1.1.1`, `0000.0.0.0` | valid / invalid |
| IP-BV-04 | exactly four octets (RFC 791) | 4 (IP-EP-01) | `1.2.3`, `1.2.3.4.5` | valid / invalid |
| IP-BV-05 | ipv4 prefix maximum 32 (RFC 4632 section 3.1) | `/31`, `/32` | `/33` (upstream, IP-PB-04) | valid / invalid |
| IP-BV-06 | ipv4 `host_bit=False`, lowest address bit | `1.1.1.0/31`, `1.1.1.1/32` | `1.1.1.1/31` | valid / invalid |
| IP-BV-07 | ipv4 `host_bit=False`, highest address bit | `128.0.0.0/1`, `0.0.0.0/0` | `128.0.0.0/0` | valid / invalid |
| IP-BV-08 | 10.0.0.0/8 (RFC 1918 section 3) | `10.0.0.0`, `10.255.255.255` | `9.255.255.255`, `11.0.0.0` | private / public |
| IP-BV-09 | 172.16.0.0/12 (RFC 1918 section 3) | `172.16.0.0`, `172.31.255.255` | `172.15.255.255`, `172.32.0.0` | private / public |
| IP-BV-10 | 192.168.0.0/16 (RFC 1918 section 3) | `192.168.0.0`, `192.168.255.255` | `192.167.255.255`, `192.169.0.0` | private / public |
| IP-BV-11 | 169.254.0.0/16 link-local (RFC 3927) | `169.254.0.0`, `169.254.255.255` | `169.253.255.255`, `169.255.0.0` | private / public |
| IP-BV-12 | 127.0.0.0/8 loopback (RFC 1122 section 3.2.1.3 g) | `127.0.0.0`, `127.255.255.255` | `126.255.255.255`, `128.0.0.0` | private / public |
| IP-BV-13 | start of class D, link-scope 224.0.0.0/24 (RFC 5771 section 4) | `224.0.0.0` | `223.255.255.255` | private / public |
| IP-BV-14 | local-scope multicast, class E, limited broadcast (RFC 2365 section 6.1, RFC 1112 section 4, RFC 1122 section 3.2.1.3 c). The docstring counts broadcast as private, and the limited broadcast address lies inside class E (240.0.0.0/4); other blocks that are not globally reachable, such as 100.64.0.0/10 or 198.18.0.0/15, are covered by no word of the docstring and are left open | `239.255.255.255`, `240.0.0.0`, `255.255.255.255` | none (top of the address space) | private |
| IP-BV-15 | ipv6 group value 0..ffff in 1-4 digits (RFC 4291 section 2.2) | `0:0:0:0:0:0:0:0`, `ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff` | 5 digits (upstream) | valid / invalid |
| IP-BV-16 | eight groups when `::` is absent | 8 (upstream) | `1:2:3:4:5:6:7`; 9 (upstream) | valid / invalid |
| IP-BV-17 | at most seven groups next to `::` | `1:2:3::5:6:7:8`, `::2:3:4:5:6:7:8` | `1:2:3:4::5:6:7:8` | valid / invalid |
| IP-BV-18 | six groups before a dotted tail, at most five with `::` | `1:2:3:4:5:6:1.2.3.4`, `1:2:3:4:5::1.2.3.4` | `1:2:3:4:5:1.2.3.4`, `1:2:3:4:5:6:7:1.2.3.4`, `1:2:3:4:5:6::1.2.3.4` | valid / invalid |
| IP-BV-19 | ipv6 prefix maximum 128 (RFC 4291 section 2.3) | `::1/127` (`/128` upstream) | `/129` (upstream, IP-PB-04) | valid / invalid |
| IP-BV-20 | ipv6 `host_bit=False`, lowest address bit | `::2/127`, `::1/128` | `::1/127` | valid / invalid |
| IP-BV-21 | ipv6 `host_bit=False`, highest address bit | `8000::/1`, `::/0` | `8000::/0` | valid / invalid |

### Flag interactions
| Rule | cidr | strict | value has `/n` | host bits set | host_bit | Expected |
|---|---|---|---|---|---|---|
| IP-DT-01 | F | F | no | - | T or F | valid |
| IP-DT-02 | F | F | yes | - | - | invalid |
| IP-DT-03 | T | T | no | - | - | invalid |
| IP-DT-04 | T | T | yes | no | F | valid |
| IP-DT-05 | T | F | no | - | F | valid (a bare address is a /32 or /128) |
| IP-DT-06 | T | F | yes | yes | T | valid |
| IP-DT-07 | T | F | yes | yes | F | invalid |
| IP-DT-08 | T | F | yes | no | F | valid |
| IP-DT-09 | any of the rules above with `private=True` (ipv4) | | | | | conjunction: valid only if the rule and the class both hold (a-b valid, c-f invalid) |

Every rule is exercised for both functions, except IP-DT-04 for ipv4, which upstream already has (`12.12.12.0/24`). `cidr=False` with `strict=True` is left out (see Open questions).

### Property-based tests
| ID | Property | Oracle |
|---|---|---|
| IP-PB-01 | an IPv4 rendering damaged by one random insert, delete or replace is accepted iff it still matches `IPv4address` | RFC 3986 section 3.2.2 ABNF transcribed to a regex |
| IP-PB-02 | every `str(IPv4Address(n))` passes with default flags, `cidr=False` and as strict `/32`; ipv6 rejects it | `ipaddress` rendering |
| IP-PB-03 | `a/p` with `host_bit=False` passes iff `a mod 2^(32-p) == 0`; it always passes with `host_bit=True` | integer arithmetic (RFC 4632 section 3.1) |
| IP-PB-04 | prefix 33-999 (ipv4) and 129-999 (ipv6) is always rejected | RFC 4632 section 3.1, RFC 4291 section 2.3 |
| IP-PB-05 | `private=True` passes iff the address is loopback, link-local, reserved, unspecified or RFC 1918; `private=False` iff it is global unicast | `ipaddress` `is_loopback`, `is_link_local`, `is_reserved`, `is_unspecified`, `is_global`, `is_multicast`, network membership; classes the docstring does not name are skipped |
| IP-PB-06 | every valid address passes exactly one of `private=True` / `private=False`, and always `private=None` | docstring (metamorphic relation) |
| IP-PB-07 | the exploded, compressed, upper-case and dotted-tail renderings of any 128-bit value pass, also as strict `/128`; ipv4 rejects them | `ipaddress` rendering (RFC 5952 canonical form) |
| IP-PB-08 | an IPv6 rendering damaged by one random edit is accepted iff it still matches `IPv6address` | RFC 3986 section 3.2.2 ABNF transcribed to a regex |
| IP-PB-09 | as IP-PB-03 for 128-bit addresses | integer arithmetic (RFC 4291 section 2.3) |

### Findings
| ID | Input | Specified (reference) | Actual | Test |
|---|---|---|---|---|
| BUG-IP-1 | `ipv4("192.168.1.0/0.0.0.255", strict=True)`; same for `/255.255.255.0` and with default flags | invalid: CIDR notation is the address, `/`, then "a decimal value between 0 and 32" (RFC 4632 section 3.1), and `strict` promises a string "strictly in CIDR notation" | `True` | `test_returns_failed_validation_on_ipv4_mask_instead_of_prefix_length[IP-EP-13a, IP-EP-13b]` |

### Open questions
- IANA special-purpose blocks the docstring does not name (`0.0.0.0/8` apart from `0.0.0.0`, `100.64.0.0/10`, `192.0.2.0/24`, `198.18.0.0/15`, `198.51.100.0/24`, `203.0.113.0/24`) pass `private=False` although `ipaddress.is_global` is False; "public" is not defined precisely enough to assert.
- Globally scoped multicast (`224.0.1.0` to `238.255.255.255`) is treated as private; whether a group address is "public" is not stated. Only the link- and local-scope edges are asserted.
- `private` on a CIDR block that straddles a class boundary (`10.0.0.0/7`, `0.0.0.0/0` both pass `private=True`): the docstring speaks of an address, not a block.
- `cidr=False` with `strict=True` is contradictory; `ipv4("8.8.8.8", cidr=False, strict=True)` is accepted.
- A prefix length with leading zeros (`1.1.1.1/024`, `::1/0128`) is accepted; RFC 4632 only says "decimal value".
- IPv6 zone ids (`fe80::1%eth0`, also `fe80::1%eth0/64`) are accepted; RFC 4007 section 11 defines them, RFC 4291 section 2.2 does not.
- Non-`str` input: `ipv4(1)` and `ipv4(b"\x01\x02\x03\x04")` return True and `ipv4(1, private=True)` raises `AttributeError`; the signature only promises `str`.
