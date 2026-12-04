## email

**Functions under test:** `validators.email(value, /, *, ipv6_address=False, ipv4_address=False, simple_host=False, rfc_1034=False, rfc_2782=False)`  
**Specification sources:** docstring; RFC 5321 section 4.1.2 (Mailbox), 4.1.3 (address literals), 4.5.3.1 (size limits); RFC 5322 section 3.2.3 (atext, dot-atom), 3.2.4 (quoted-string), 3.4.1 (addr-spec); RFC 1034 section 3.1 and RFC 1035 section 2.3.4 (names, labels, sizes); RFC 2782 (service labels). Where the two mail RFCs differ (CFWS, comments, obsolete forms) the RFC 5321 `Mailbox` is the reference, as upstream already does (`a @x.cz` is invalid).

### Input model
| Characteristic | Partitions |
|---|---|
| Number of `@` outside a quoted-string | 1; 0 (invalid); 2 or more (invalid) |
| Form of the local part | dot-atom; quoted-string; empty (invalid); quoted-string mixed with other text (invalid) |
| Dots in a dot-atom | none; single dots between atoms; leading, trailing or consecutive (invalid) |
| Character in a dot-atom | letter (either case); digit; one of the 19 atext specials; RFC 5322 special ``()<>[]:;@\,"`` (invalid); space or control (invalid) |
| Content of a quoted-string | empty; printable text (dots, specials, `@`); space; quoted-pair; bare `"` or `\` (invalid); LF, NUL (invalid) |
| Length of the local part | 0 (invalid); 1..64; 65 or more (invalid) |
| Form of the domain part | dotted name; single label; name with trailing dot; `_service._proto` name; `[IPv4]`; `[IPv6]`; IP address without brackets (invalid); malformed name or literal (invalid) |
| Length of the domain part | name up to 253 characters and labels up to 63; longer (invalid) |
| Letter case | lower; upper; mixed |
| Whitespace around or inside | none; present (invalid) |
| Flags | `ipv6_address`, `ipv4_address`, `simple_host`, `rfc_1034`, `rfc_2782`: each off / on |

### Equivalence classes
| ID | Class | Expected | Representative value | Covered by upstream? |
|---|---|---|---|---|
| EM-EP-01 | Dot-atom of letters at a dotted domain (baseline) | valid | `email@here.com` | yes (not repeated) |
| EM-EP-02 | Local part of digits only | valid | `12345@example.com` | no |
| EM-EP-03 | Local part with one of the 19 atext specials ``!#$%&'*+-/=?^_`{\|}~``, one case each (id suffix `-xHH` = code point) | valid | `a!b@example.com` | partly (`-`) |
| EM-EP-04 | Several atoms joined by single dots | valid | `a.b.c.d@example.com` | partly (one dot) |
| EM-EP-05 | Upper- or mixed-case letters in both parts | valid | `USER@EXAMPLE.COM` | no |
| EM-EP-06 | Quoted-string with text illegal in a dot-atom (consecutive dots, specials) | valid | `"john..doe"@example.com` | no |
| EM-EP-07 | Quoted-string containing a space | valid | `"john smith"@example.com` | no |
| EM-EP-08 | Quoted-string containing `@` | valid | `"a@b"@example.com` | no (upstream asserts the opposite) |
| EM-EP-09 | Quoted-pair: backslash before `"`, `\`, space or a letter | valid | `"a\"b"@example.com` | partly (`\` + HTAB) |
| EM-EP-10 | Dot at the start, at the end or doubled in a dot-atom | invalid | `.user@example.com` | no |
| EM-EP-11 | Unquoted RFC 5322 special ``()<>[]:\,"``, one case each | invalid | `a(b@example.com` | partly (`;`) |
| EM-EP-12 | Unquoted control character (HTAB, NUL, DEL) | invalid | `us\ter@example.com` | partly (space, LF) |
| EM-EP-13 | Malformed quoted-string: missing or extra `"`, text after it, escaped closing quote, raw LF or NUL | invalid | `"user@example.com` | partly (`\` + LF) |
| EM-EP-14 | No `@` | invalid | `abc` | yes (not repeated; see EM-PB-06) |
| EM-EP-15 | Two or more unquoted `@` | invalid | `user@name@example.com` | partly (adjacent `@@`) |
| EM-EP-16 | Other address syntax: name-addr, angle-addr, `mailto:` URI | invalid | `<user@example.com>` | no |
| EM-EP-17 | Whitespace before, after or inside the address (space, LF, CRLF) | invalid | `user@example.com\n` | partly (space before `@`) |
| EM-EP-18 | Domain made of IDNA A-labels | valid | `user@xn--fsqu00a.xn--0zwm56d` | partly (U-labels) |
| EM-EP-19 | Malformed domain name: empty label, `_`, non-LDH character, all-numeric TLD, port | invalid | `user@example..com` | partly |
| EM-EP-20 | Well-formed IPv4 literal with `ipv4_address` | valid | `user@[192.0.2.1]` | no (tested as EM-DT-07) |
| EM-EP-21 | Well-formed IPv6 literal with `ipv6_address`: full form, upper-case hex, IPv4-mapped, each with the `IPv6:` tag that RFC 5321 4.1.3 requires | valid (BUG-EMAIL-4) | `user@[IPv6:2001:DB8::1]` | no |
| EM-EP-22 | IPv6 literal carrying the RFC 5321 `IPv6:` tag (EM-EP-22a is the same input as EM-DT-08-ipv6) | valid (BUG-EMAIL-4) | `user@[IPv6:2001:db8::1]` | no |
| EM-EP-23 | Malformed IPv4 literal: 3 or 5 numbers, prefix length | invalid | `user@[192.0.2]` | no |
| EM-EP-24 | Malformed IPv6 literal: non-hex digit, two `::`. Written without the `IPv6:` tag on purpose, so that the value reaches the IPv6 parser; a tagged value is already rejected because of BUG-EMAIL-4 | invalid | `user@[2001:db8::g]` | no |
| EM-EP-25 | Missing bracket or empty brackets | invalid | `user@[192.0.2.1` | no |
| EM-EP-26 | Repeated brackets | invalid | `user@[[192.0.2.1]]` | no |
| EM-EP-27 | Brackets around a host name instead of an address | invalid | `user@[example.com]` | no |

### Boundary values
| ID | Boundary (source) | Just inside | On / just outside | Expected |
|---|---|---|---|---|
| EM-BV-01 | Local part has at least 1 character (RFC 5321 4.1.2, `Atom = 1*atext`) | – | 1: `a@example.com` / 0: `@example.com` | valid / invalid |
| EM-BV-02 | Local part at most 64 octets (RFC 5321 4.5.3.1.1), dot-atom | 63 | 64 / 65 | valid, valid / invalid |
| EM-BV-03 | Same limit, quoted-string (the two quotes count) | – | 64 / 65 | valid / invalid |
| EM-BV-04 | Quoted-string content may be empty (RFC 5321 4.1.2, `*QcontentSMTP`) | – | 0: `""@example.com` | valid |
| EM-BV-05 | Domain name at most 253 characters, i.e. 255 octets on the wire (RFC 1035 2.3.4; RFC 5321 4.5.3.1.2) | 252 | 253 / 254 | valid, valid / invalid |
| EM-BV-06 | Same limit with the root dot and `rfc_1034=True` (the dot adds no octet) | 252 + `.` | 253 + `.` / 254 + `.` | valid, valid / invalid |
| EM-BV-07 | Label at most 63 octets (RFC 1035 2.3.4), dotted name | – | 63 / 64 | valid / invalid |
| EM-BV-08 | Same limit, single label with `simple_host=True` | 1: `user@a`; 62 | 63 / 64 | valid, valid (62 and 63: BUG-EMAIL-8) / invalid |
| EM-BV-09 | IPv4 number 0..255 (RFC 5321 4.1.3, `Snum`) | `[0.0.0.0]` | `[255.255.255.255]` / `[256.255.255.255]` | valid, valid / invalid |
| EM-BV-10 | IPv6 without `::` has exactly 8 groups (RFC 5321 4.1.3, `IPv6-full`); the invalid values are untagged for the reason given at EM-EP-24 | – | 8 (tagged literal) / 7 and 9 groups | valid (BUG-EMAIL-4) / invalid |

### Flag interactions
V = valid, I = invalid, – = not tested. Test ids are `EM-DT-<row>-<flags>`; all rows use the local part `user`.

| ID | Domain part | no flag | `simple_host` | `rfc_1034` | `rfc_2782` | `ipv4_address` | `ipv6_address` | Combinations |
|---|---|---|---|---|---|---|---|---|
| EM-DT-01 | `example.com` | V (upstream) | V | V | V | open question | open question | – |
| EM-DT-02 | `localhost` | I (upstream) | V | I | I | – | – | – |
| EM-DT-03 | `example.com.` | I | – | V | I | – | – | – |
| EM-DT-04 | `localhost.` | – | I | I | – | – | – | `simple_host` + `rfc_1034`: V |
| EM-DT-05 | `_sip._tcp.example.com` | I | – | I | V | – | – | – |
| EM-DT-06 | `_sip._tcp.example.com.` | – | – | I | I | – | – | `rfc_1034` + `rfc_2782`: V |
| EM-DT-07 | `[192.0.2.1]` | I | – | – | – | V | I | both IP flags: V; the three other flags: I |
| EM-DT-08 | `[2001:db8::1]`; where V is expected, the tagged literal `[IPv6:2001:db8::1]` | I | – | – | – | I | V (BUG-EMAIL-4) | both IP flags: V (BUG-EMAIL-4) |
| EM-DT-09 | `192.0.2.1` | I (upstream) | I | – | – | I | – | – |
| EM-DT-10 | `2001:db8::1` | I | – | – | – | – | I | – |

### Property-based tests
| ID | Property | Oracle |
|---|---|---|
| EM-PB-01 | Every address from `st.emails()` is valid and stays valid after `swapcase()` | Hypothesis' RFC 5322 / RFC 1035 generator; names are case-insensitive (RFC 1035 2.3.3) |
| EM-PB-02 | A generated dot-atom over the whole atext alphabet (1 to 131 characters) is valid exactly when it has at most 64 characters | construction from the grammar; `len` |
| EM-PB-03 | `user@[a.b.c.d]` with numbers 0..400 is valid under `ipv4_address` exactly when the standard library parses it; never valid with no flag or with `ipv6_address` only | `ipaddress.IPv4Address` |
| EM-PB-04 | For any IPv6 address, compressed or exploded, the literal `user@[addr]` is invalid with no flag and with `ipv4_address` only | `ipaddress.IPv6Address` (`st.ip_addresses(v=6)`) |
| EM-PB-05 | Inserting one C0 control, space or DEL at any position of a valid unquoted address makes it invalid | the RFC 5321 4.1.2 grammar has no such character outside a quoted-string |
| EM-PB-06 | Text over atext, `.` and `@` with no `@` or with two to four `@` is invalid | number of `@` by construction (`str.count`) |

### Findings
| ID | Input | Specified (reference) | Actual | Test |
|---|---|---|---|---|
| BUG-EMAIL-1 | `email('"a\\"b"@example.com')` | valid: `quoted-pairSMTP = %d92 %d32-126` (RFC 5321 4.1.2; RFC 5322 3.2.1) | `ValidationError`; only backslash + HTAB and backslash + `.` pass | `test_returns_true_on_quoted_pair_in_quoted_string` |
| BUG-EMAIL-2 | `email('"john smith"@example.com')` | valid: `qtextSMTP` starts at `%d32` (RFC 5321 4.1.2); FWS inside quoted-string (RFC 5322 3.2.4) | `ValidationError` | `test_returns_true_on_space_in_quoted_string` |
| BUG-EMAIL-3 | `email('"a@b"@example.com')` | valid: `@` is `%d64`, inside `qtextSMTP = ... / %d35-91 / ...` (RFC 5321 4.1.2) | `ValidationError`; every second `@` is rejected, and upstream pins `"test@test"@example.com` as invalid | `test_returns_true_on_at_sign_in_quoted_string` |
| BUG-EMAIL-4 | `email('user@[IPv6:2001:db8::1]', ipv6_address=True)` | valid: `IPv6-address-literal = "IPv6:" IPv6-addr` (RFC 5321 4.1.3) | `ValidationError`; only the untagged form passes, which RFC 5321 does not define | `test_returns_true_on_tagged_ipv6_address_literal` (8 cases: EM-EP-21, EM-EP-22, EM-DT-08, EM-BV-10) |
| BUG-EMAIL-5 | `email('user@[[192.0.2.1]]', ipv4_address=True)` | invalid: exactly one `[` ... `]` pair (RFC 5321 4.1.3); `dtext` excludes brackets (RFC 5322 3.4.1) | `True`; also for `[192.0.2.1]]` | `test_returns_failed_validation_on_repeated_brackets` |
| BUG-EMAIL-6 | `email('user@[example.com]', ipv4_address=True)` | invalid: the brackets hold an IPv4 or tagged IPv6 address (RFC 5321 4.1.3; docstring: "the domain part is an IPv4 address") | `True` | `test_returns_failed_validation_on_bracketed_host_name` |
| BUG-EMAIL-7 | `email('user@' + N + '.', rfc_1034=True)` with `N` a legal 253-character name | valid: `rfc_1034` allows the root dot (docstring), the dot adds no octet to the 255 on the wire (RFC 1035 2.3.4 and 3.1), and the same name without the dot is accepted | `ValidationError`; the dot is counted against 253, which `domain()` and `hostname()` do not do | `test_returns_true_on_longest_name_with_trailing_dot` |
| BUG-EMAIL-8 | `email('user@' + 'a' * 63, simple_host=True)` | valid: a label has at most 63 octets (RFC 1035 2.3.4; RFC 1123 2.1) | `ValidationError` for 62 and 63 characters | `test_returns_true_on_longest_simple_host_label` |

### Open questions
- `ipv4_address` / `ipv6_address` with an ordinary domain (`user@example.com`): the docstring does not say whether the flag adds the literal form or requires it. The implementation requires brackets; not asserted.
- Untagged IPv6 literal (`user@[2001:db8::1]`): RFC 5321 4.1.3 requires the `IPv6:` tag, while RFC 5322 3.4.1 (`domain-literal`) and Django accept it without, and the docstring does not say which form the flag enables. **Decided in the second review (2026-11-24):** RFC 5321 is the reference of this design, so no test asserts that the untagged form is valid. The valid cases of EM-EP-21, EM-DT-08 and EM-BV-10 use the tagged form and are expected failures of BUG-EMAIL-4; that the library accepts the untagged form is recorded there and not asserted as an error.
- Non-ASCII local parts: upstream accepts Latin letters (`Łókaść@email.com`), outside RFC 5321 and only covered by RFC 6531, which is not cited. Left unasserted: 33 × `ł` (66 octets) passes the 64-octet limit, U+00A0 is accepted, CJK is rejected.
- RFC 5322-only forms: comments (`user(comment)@example.com`), `obs-local-part` (`a."b"@example.com`), `obs-qtext` controls in a quoted-string (`"a\x01b"` is accepted, HTAB is not). EM-EP-17 rejects surrounding whitespace although RFC 5322 would read it as CFWS.
- Total length: RFC 5321 4.5.3.1.3 limits a path to 256 octets (an address of 254), yet a 64-octet local part with a 253-character domain is accepted. **Decided in the second review:** section 4.5.3.1 calls its sizes minimums that every implementation must be able to receive and asks implementations to impose no limits where possible, so a longer address is not invalid for that reason, and the library does not implement the size. The boundary values of EM-BV-05 and EM-BV-06 are therefore addresses of 257 to 259 characters, and no test asserts a verdict because of total length.
- Left to the other validators: leading zero in an IPv4 literal (`[127.0.0.01]`, allowed by `Snum`, rejected), IPv6 zone id (`[::1%eth0]`, accepted), one-letter TLD (`user@example.c`, rejected), all-numeric simple host (`user@127`, accepted).
