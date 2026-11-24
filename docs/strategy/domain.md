## domain

**Functions under test:** `validators.domain(value, /, *, consider_tld=False, rfc_1034=False, rfc_2782=False)`
**Specification sources:** docstring; RFC 1034 §3.1 (case, trailing dot), §3.5 (preferred name syntax); RFC 1035 §2.3.4 (label ≤ 63 octets, name ≤ 255 octets = 253 characters); RFC 1123 §2.1; RFC 3696 §2; RFC 2782 (`_service._proto.name`); IDNA: RFC 3490 §4.1, RFC 3454 (tables B.1, C, §6), RFC 3492, RFC 5890 §2.3, RFC 5891 §4.2.3, RFC 5892, RFC 5893; RFC 2606 §2 (reserved TLDs); the IANA list `_tld.txt`.

Tests: `tests/spec/test_spec_domain.py` (25 functions, 124 cases). Classes marked "yes" are left to upstream, no upstream case is repeated.

### Input model
| Characteristic | Partitions |
|---|---|
| Emptiness | empty (invalid); non-empty |
| Number of labels | 1 (rejected, see open questions); 2; 3 or more; 126 / 127 (limit set by total length) |
| Label length, per position (first / middle / last) | 0 = leading or doubled dot (invalid); 1; 2-62; 63; 64+ (invalid) |
| Total length, encoded, trailing dot excluded | up to 252; 253; 254+ (invalid) |
| ASCII characters of a label | letters in either case; digits; interior hyphen; edge hyphen (invalid); underscore; other punctuation and control characters (invalid); whitespace (invalid) |
| Last label (TLD) form | alphabetic; A-label `xn--`; all-numeric (invalid); edge hyphen (invalid); underscore (invalid); one letter or digit-bearing (open question) |
| Trailing dots | 0; 1; 2+ (invalid) |
| Non-ASCII content | none; LTR U-label; RTL U-label; compatibility character (invalid); invisible B.1 character (invalid); dot look-alike (invalid); prohibited code point (invalid); mixed-direction label (invalid); U-label with edge hyphen or non-LDH ASCII (invalid); Unicode space (invalid) |
| TLD registry status | listed (first / last entry, ccTLD, gTLD, IDN, any case); not listed (reserved, near miss of a listed one) |
| Flag `consider_tld` | off; on |
| Flag `rfc_1034` | off; on |
| Flag `rfc_2782` | off; on |

### Equivalence classes
| ID | Class | Expected | Representative value | Covered by upstream? |
|---|---|---|---|---|
| DM-EP-01 | Lower-case LDH name, two labels, alphabetic TLD | valid | `example.com` | yes |
| DM-EP-02 | Upper or mixed-case letters (RFC 1034 §3.1) | valid | `EXAMPLE.COM` | partly |
| DM-EP-03 | Interior hyphen, single or run | valid | `my-example.com` | partly (A-labels only) |
| DM-EP-04 | All-digit or digit-leading label before the TLD (RFC 1123 §2.1) | valid | `11.com` | yes |
| DM-EP-05 | Three or more labels | valid | `sub1.sub2.sample.co.uk` | yes |
| DM-EP-06 | A-label, also with upper-case ACE prefix | valid | `XN--BCHER-KVA.example` | partly (lower case) |
| DM-EP-07 | Left-to-right U-label in any position | valid | `www.müller.example.com` | partly (first, last) |
| DM-EP-08 | Right-to-left U-label (Arabic, Hebrew) | valid | Arabic "example" under the IDN ccTLD of Egypt | no |
| DM-EP-09 | Empty string | invalid | `""` | no |
| DM-EP-10 | Empty label: leading dot, doubled dot | invalid | `.example.com` | partly |
| DM-EP-11 | Hyphen at the edge of an ASCII label, hyphen-only label (RFC 3696 §2) | invalid | `www.-example.com` | partly (first label, TLD start) |
| DM-EP-12 | Underscore while `rfc_2782` is off | invalid | `exa_mple.com` | partly (label edges, TLD) |
| DM-EP-13 | Other ASCII punctuation or control character (RFC 3696 §2) | invalid | `example.com/` | partly (`/ : ! ?`) |
| DM-EP-14 | ASCII whitespace anywhere, including a trailing newline | invalid | `example.com\n` | no |
| DM-EP-15 | Unicode whitespace | invalid | `exam<U+00A0>ple.com` | no |
| DM-EP-16 | All-numeric TLD (RFC 1123 §2.1, RFC 3696 §2) | invalid | `a.123` | yes |
| DM-EP-17 | Compatibility characters (not NFKC-stable; RFC 5892 DISALLOWED) | invalid | `<U+FB01>sh.com` | yes (2 other kinds added) |
| DM-EP-18 | Invisible characters of RFC 3454 table B.1 | invalid | `exam<U+00AD>ple.com` | yes |
| DM-EP-19 | Dot look-alikes U+3002, U+FF0E, U+FF61 | invalid | `example<U+3002>com` | yes |
| DM-EP-20 | Code points prohibited in IDNs (RFC 3454 C.3, C.6, C.8; RFC 5892) | invalid | `exam<U+202E>ple.com` | no |
| DM-EP-21 | Label mixing RTL and LTR letters (RFC 3454 §6, RFC 5893 §2) | invalid | `a<U+05D0>.com` | no |
| DM-EP-22 | Non-LDH ASCII inside a U-label (RFC 3490 §4.1 step 3a) | invalid | `ü!.com` | no |
| DM-EP-23 | U-label with leading or trailing hyphen (RFC 5891 §4.2.3.1) | invalid | `-bücher.de` | no (BUG-DOMAIN-1) |
| DM-EP-24 | Trailing dot while `rfc_1034` is off | invalid | `example.com.` | partly (`example.`) |
| DM-EP-25 | SRV owner name `_service._proto.name` with `rfc_2782` | valid | `_sip._tcp.example.com` | partly (no SRV form) |
| DM-EP-26 | `consider_tld`: listed TLD in lower case | valid | `example.com` | yes |
| DM-EP-27 | `consider_tld`: listed TLD in upper or mixed case, ASCII or A-label | valid | `example.COM` | no |
| DM-EP-28 | `consider_tld`: listed IDN TLD given as U-label (Cyrillic, RTL, Han) | valid | `пример.рф` | partly (lower case) |
| DM-EP-29 | `consider_tld`: well-formed TLD not listed (RFC 2606 §2 names, prefix or suffix of a listed TLD) | invalid | `example.test` | partly |
| DM-EP-30 | Same TLD while `consider_tld` is off | valid | `example.test` | partly |

### Boundary values
| ID | Boundary (source) | Just inside | On / just outside | Expected |
|---|---|---|---|---|
| DM-BV-01 | Hyphen position in a label (RFC 3696 §2) | 2nd `a-bc.com`, penultimate `ab-c.com` | first / last character (upstream) | inside valid, edge invalid |
| DM-BV-02 | Middle label length 1..63 (RFC 1035 §2.3.4); first label is upstream | 1, 63 | 64 | valid / invalid |
| DM-BV-03 | Last label length ≤ 63 | 63 | 64 | valid / invalid |
| DM-BV-04 | Label with leading `_` under `rfc_2782` ≤ 63 | `_` + 62 | `_` + 63 | valid / invalid |
| DM-BV-05 | A-label of a U-label ≤ 63 (limit applies to the encoded form) | 57 x `ü` = 63 | 58 x `ü` = 64 | valid / invalid |
| DM-BV-06 | Name ≤ 253 with every label at its maximum | 63.63.63.61 = 253 | 63.63.63.62 = 254 | valid / invalid |
| DM-BV-07 | Same with `rfc_1034`; the trailing dot is not counted | 253 + `.` | 254 + `.` | valid / invalid |
| DM-BV-08 | Number of labels at the 253 limit | 126 labels = 253 | 127 labels = 254 | valid / invalid |
| DM-BV-09 | Encoded length of an IDN (235 / 236 characters raw) | 253 encoded | 254 encoded | valid / invalid |
| DM-BV-10 | Number of trailing dots with `rfc_1034` | 1 (upstream, DM-DT) | 2 `example.com..` | valid / invalid |
| DM-BV-11 | Ends of the IANA list, read from the file | first entry (`aaa`) | last entry (`zw`) | both valid |

### Flag interactions
A = `www.example.org`; B = `_sip._tcp.example.com.`; C = `_sip._tcp.example.test.` (underscore labels and trailing dot; C has a reserved TLD).

| Rule | consider_tld | rfc_1034 | rfc_2782 | A | B | C |
|---|---|---|---|---|---|---|
| DM-DT-01 | F | F | F | valid | invalid | invalid |
| DM-DT-02 | F | F | T | valid | invalid | invalid |
| DM-DT-03 | F | T | F | valid | invalid | invalid |
| DM-DT-04 | F | T | T | valid | valid | valid |
| DM-DT-05 | T | F | F | valid | invalid | invalid |
| DM-DT-06 | T | F | T | valid | invalid | invalid |
| DM-DT-07 | T | T | F | valid | invalid | invalid |
| DM-DT-08 | T | T | T | valid | valid | invalid |
| DM-DT-09 | T | T | T | a name with an unrelated defect (edge hyphen, punctuation, whitespace, empty label, numeric TLD) stays invalid | | |

### Property-based tests
| ID | Property | Oracle |
|---|---|---|
| DM-PB-01 | Every name generated from the preferred syntax (labels 1..63, total ≤ 253, either case) is valid, with or without the relaxing flags | generator built from the RFC 1034 §3.5 / RFC 1123 §2.1 grammar |
| DM-PB-02 | Inserting one ASCII character other than letter, digit, `-`, `.` anywhere in such a name makes it invalid | character set of RFC 3696 §2 |
| DM-PB-03 | `name.` is valid only with `rfc_1034`; `name..` never | metamorphic relation from the docstring |
| DM-PB-04 | A label of n characters at any position before the TLD is valid iff n ≤ 63 | arithmetic (RFC 1035 §2.3.4) |
| DM-PB-05 | A U-label and its A-label get the same verdict, valid iff the A-label has ≤ 63 characters | standard-library `punycode` codec (RFC 3492), not the `idna` codec the validator uses |
| DM-PB-06 | With `consider_tld`, every listed TLD is accepted in lower, upper and capitalised form | `_tld.txt` parsed by the test |
| DM-PB-07 | A random alphabetic TLD that is not listed is valid without `consider_tld` and invalid with it | `_tld.txt` parsed by the test |

### Findings
| ID | Input | Specified (reference) | Actual | Test |
|---|---|---|---|---|
| BUG-DOMAIN-1 | `domain("-bücher.de")`; also `bücher-.de`, `www.-bücher.de`, `example.ü-` | `ValidationError`: a U-label must not start or end with a hyphen (RFC 5891 §4.2.3.1; RFC 3490 §4.1 step 3b; RFC 3696 §2) | `True`: the label is encoded to `xn---bcher-4ya` before the hyphen check, which then passes; ASCII `-bucher.de` is rejected | `test_returns_failed_validation_on_idn_label_with_edge_hyphen` (4 cases, DM-EP-23) |

### Open questions
- Single-label names (`localhost`, `com`) and the root `.` are rejected. RFC 1034 §3.1 allows them, the docstring is silent, upstream expects `example` to fail.
- TLD shape: `example.a` (one letter) and `example.a1` (digit last) are rejected while `example.1a` and `example.c0m` pass. RFC 3696 §2 only excludes all-numeric TLDs, RFC 1123 §2.1 says the TLD "will be alphabetic"; not asserted either way.
- IDNA edition: `♥.com`, emoji labels, a label starting with a combining mark, fake A-labels (`xn--a.com`) and reserved `ab--cd.com` are accepted (IDNA 2003 codec) but are not valid under IDNA 2008 (RFC 5892, RFC 5891 §4.2.3, RFC 5890 §2.3). An upper-case U-label (`ПРИМЕР.РФ`) is valid only through the case mapping of IDNA 2003. Upstream's own tests accept it, so the library's choice is clear; the standards still disagree, and since the second review (2026-11-24) this design does not assert it (DM-EP-28 uses lower case).
- `rfc_2782`: a lone `_` label and underscores anywhere in a label are accepted and `__` is rejected; RFC 2782 only defines one leading underscore on the service and protocol labels.
- The docstring says `UnicodeError` is raised; the `@validator` decorator returns a `ValidationError` instead (upstream tests rely on it).
- `consider_tld` accepts `.onion` (RFC 7686, not in the IANA list); `.onion` is not tested. `PYVLD_CACHE_TLD` is undocumented; a follow-up test of the review (`tests/review/`) checks that switching it on changes no verdict.
