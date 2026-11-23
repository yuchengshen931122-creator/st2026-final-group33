# Independent review: findings, LLM test review and test design

Reviewer: independent AI agent (Claude Fable 5.2), 2026-11-24. Scope: the 21 findings and
the upstream reports (sent and drafted), the review decisions for the 70 LLM-generated
tests that passed the filters, and the traceability of the specification-based test design.

## Summary

| Part | Items checked | AGREE | DISAGREE | UNSURE |
|---|---|---|---|---|
| Task 1a: findings F-01 to F-21 (actual verdict, specified verdict, class, cause) | 21 | 17 | 2 | 2 |
| Task 1b: upstream documents (README, sent report F-09, four drafts; 24 code examples) | 6 | 1 | 5 | 0 |
| Task 2: LLM tests that passed F0-F3 (57 accepted, 13 rejected) | 70 | 65 | 4 | 1 |
| Task 3: design rows read against their tests (card 10, domain 10) | 20 | 20 | 0 | 0 |
| Three report numbers (864 / 66, 57, 21 = 16 + 5) | 3 | 3 | 0 | 0 |

All 38 reproduction expressions of the register give the recorded actual verdict, and all
24 code examples in the upstream documents give the output shown. The disagreements are
about scope, cause, classification, and about what is asserted or sent.

Disagreements and open points, one line each:

1. **F-01 (DISAGREE, scope):** `url` is listed as an affected module, but in `url()` the
   same code change made the validator stricter in the direction of RFC 3986; the `url.py`
   part of PR #585 would make `url()` accept `http://a\"b@example.com/`, against F-18.
2. **F-21 (DISAGREE, cause):** "only the scheme is checked" is not true; path, query,
   fragment and a remote authority are still checked.
3. **F-04 (UNSURE, class):** the behaviour is inherited from Django exactly like F-02, yet
   F-02 is a deviation and F-04 a defect.
4. **F-06 (UNSURE, specified verdict):** the reproduction is a 259-character address, over
   the 254-character limit that follows from RFC 5321 4.5.3.1.3, which
   `docs/strategy/email.md` itself lists as an open question.
5. **Four drafts (DISAGREE with sending them):** each one duplicates an upstream item that
   is already open: #567/#568 (card digits), #544 (63-character label), #535 (hostname
   brackets, by a maintainer), #526 (tagged IPv6 literal, maintainer wants to merge it).
6. **Upstream README (DISAGREE, incomplete):** the three issue/PR pairs already sent also
   have older open counterparts (#580/#581, #535, #538); PR #586 would newly accept
   `user@[2001:db8::1%]]`, and the sentence in issue #583 that says otherwise is wrong.
7. **LLM tests `email:70.1#a2` and `email:78.0#a1` (DISAGREE, should be rejected):** both
   assert that the untagged literal `user@[2001:db8::1]` is valid; RFC 5321 4.1.3 requires
   the `IPv6:` tag (the project's own F-04).
8. **LLM test `domain:54.1#a1` (DISAGREE, should be R4):** asserts that `EXÄMPLE.COM` is
   valid; IDNA 2003 maps it, IDNA 2008 disallows upper-case input.
9. **LLM test `domain:116.4#a1` (DISAGREE, should be R4):** asserts that the single label
   `com` is not a domain; RFC 1034 3.1 allows it and the domain strategy lists this as an
   open question.
10. **LLM test `email:63.2#a1` (UNSURE):** asserts that a 258-character address is valid
    (same open question as point 4).

## Method

What I ran (repository root, `PYTHONUTF8=1`, Python 3.13.9 from `C:/g33work/venv`,
`G33_WORK=C:/g33work/review-b`; scripts and downloaded texts are in that scratch directory,
nothing in the repository was written):

- `repro.py`: evaluates every `repro` expression of `docs/findings.json` against
  `target/validators/src` (38 expressions). `probe1.py`, `probe2.py`: about 200 additional
  expressions around each finding (controls, neighbours, the claims made in titles and
  causes). `run_drafts.py`: extracts and evaluates every `>>>` line of the four drafts and
  of `docs/upstream/F-09-private-flag-ipv6.md`.
- Read `email.py`, `hostname.py`, `url.py`, `domain.py`, `ip_address.py`, `card.py` of the
  pinned library completely; line numbers below refer to these files.
- Standards: fetched with `curl` from `https://www.rfc-editor.org/rfc/rfcNNNN.txt`:
  RFC 952, 1034, 1035, 1123, 1918, 2782, 3490, 3696, 3986, 4193, 4291, 4343, 4632, 5321,
  5322, 5890, 5891, 5892, 5894, 6874, 8089, 9110, 9844. Quotes below are copied from
  these files.
- Upstream state: GitHub REST API (`api.github.com/repos/python-validators/validators`),
  unauthenticated, on 2026-11-24: issues and pull requests #451-#453, #515, #521, #526,
  #535, #544, #564, #567, #568, #580-#587, the list of open items, commit `af69a68`, the
  diffs of PR #585 and #586, the diff of the branches `fix-bracketed-host-literals` (PR
  #535) and `fix-ipv6-zone-id-controls` (PR #537), and the HTML page of discussion #591.
  Django's `django/core/validators.py` (main branch) for the "inherited from Django" claims.
- LLM tests: dumped the `code` of all 70 candidates with `F3` true from
  `results/llm/opus-5-5/*.json`, read each one, compared the statements of every R2 pair
  with `ast`, and ran `pytest tests/llm` (57 passed). The `idna` package 3.20 in the venv
  (an IDNA 2008 implementation) was used as executable evidence for two items.
- Traceability: `trace.py` extracts the ids of the first table column of
  `docs/strategy/<module>.md` and the ids from
  `python -m pytest --collect-only -q tests/spec/test_spec_<module>.py`;
  `check_card_rows.py` recomputes prefix, length and Luhn validity of the 113 literal card
  values with an independent Luhn function; the domain boundary helpers were recomputed.
- Numbers: `pytest tests/spec -q -p no:cacheprovider -rx` (798 passed, 66 xfailed), count
  of `strict=True` markers, `results/report_numbers.json`.

What I did not check:

- ISO/IEC 7812-1 itself (not free). Confirmed only from secondary public sources: the
  Wikipedia articles "ISO/IEC 7812" and "Payment card number", and a web search that
  summarises ISO's 2016 news notice and the previewed foreword of the 2017 edition. They
  agree on: PAN = IIN + individual account identification + check digit (Luhn, Annex B),
  at most 19 digits, minimum raised from 8 to 10 digits in the 2017 edition. Not
  confirmed: the clause numbers given in the register and in `docs/strategy/card.md`
  ("clause 4", "4.1", "3.8"), the exact wording of the quotations there, and any wording
  about "decimal digits 0-9".
- No git command was run. That the submodule is at `22786cc` was read from
  `.git/modules/target/validators/HEAD` and confirmed with the GitHub API (`master` =
  `22786cc`, `__version__` = 0.36.0); whether the working tree is unmodified was not checked.
- No `pipeline.*` command was needed or run; no mutant was probed. The EQUIVALENT /
  NO_SPEC_TEST claims in `llm/REVIEW.md` were not re-reviewed (outside the 70 tests).
- Diffs of the upstream PRs #538, #544 and #568 were not read (title and description only).
- The statement "mail software commonly tolerates" the untagged IPv6 literal was not checked
  against any mail server.
- For Task 3 only `card` and `domain` rows were read against the test code; the other four
  modules were checked mechanically only.
- GitHub state is as of the time of the fetch; it can change.

## Results

### Task 1a: the 21 findings

"Actual" = verdict of the pinned library, reproduced with `repro.py`. Class and cause were
checked against the source and, where stated, against upstream history.

| ID | Recorded (specified / class) | My verdict | Evidence |
|---|---|---|---|
| F-01 | valid / defect; modules email, url | **DISAGREE** (scope) | Actual: `email('"a\\"b"@example.com')` invalid. Rule: RFC 5321 4.1.2 `quoted-pairSMTP = %d92 %d32-126`. Loop over %d9, %d32-126: only TAB and `.` accepted after a backslash, so the title is exact. Cause confirmed: diff of `af69a68` (2024-04-02) replaces `\\[\001-\011\013\014\016-\177]` by `\\[\011.]` in `email.py` and `url.py`. But for `url` there is no reproduction, no xfail test, and RFC 3986 3.2.1 has no quoted pairs: on master `url('http://a\\"b@example.com/')` is invalid, which is what RFC 3986 requires. |
| F-02 | valid / deviation | AGREE | Actual invalid. Rule: RFC 5321 4.1.2 `qtextSMTP = %d32-33 / %d35-91 / %d93-126`. Cause confirmed in Django: quoted-string class is `[\001-\010\013\014\016-\037!#-\[\]-\177]`, which starts at `!`. See F-04 for the class. |
| F-03 | valid / deviation | AGREE | Actual invalid. Rule: `%d35-91` contains %d64. Cause: `email.py` line 58. Upstream test pins `"test@test"@example.com` as invalid, and a maintainer closed PR #515 on 2026-10-22 with "I'm going to keep the one-`@` rule". |
| F-04 | valid / defect | **UNSURE** (class) | Actual: tagged form invalid, untagged `email('user@[2001:db8::1]', ipv6_address=True)` valid. Rule: RFC 5321 4.1.3 `IPv6-address-literal = "IPv6:" IPv6-addr`. Specified verdict right. The cause text omits that this is Django's behaviour too: Django's `literal_regex` is `\[([A-F0-9:.]+)\]\Z`, which cannot match `IPv6:`. Same origin as F-02, different class. |
| F-05 | invalid / defect | AGREE | Actual: all three valid. Rules: RFC 5321 4.1.2 `address-literal = "[" ( ... ) "]"`; RFC 5322 3.4.1 `dtext = %d33-90 / %d94-126`; RFC 3986 3.2.2 `IP-literal = "[" ( IPv6address / IPvFuture ) "]"`. Cause: `email.py` line 70, `hostname.py` line 40. Also valid today: `user@[[192.0.2.1]`, `user@[192.0.2.1]]`, `hostname('[[::1]:22')`. |
| F-06 | valid / defect | **UNSURE** (specified verdict) | Actual invalid; `email('user@' + N)` valid, `domain(N + '.', rfc_1034=True)` valid, so the cause (`len(domain_part) > 253`, line 63) is right. Rule: RFC 1035 2.3.4 "names 255 octets or less" (N is 255 octets on the wire). But RFC 5321 4.5.3.1.3 limits a path to 256 octets "including the punctuation", and `len('user@' + N + '.')` is 259. No address with a 253-character domain and a root dot fits that limit. |
| F-07 | invalid / defect | AGREE | Actual: all three valid. Email: docstring "When the domain part is an IPv4 address" and RFC 5321 4.1.3 (`example.com` is neither `Snum 3("." Snum)` nor a tagged literal). Hostname: RFC 3986 3.2.2, brackets are "the only place where square bracket characters are allowed". Title is imprecise: `[127.0.0.1]` is an IP address (see corrections). |
| F-08 | valid / defect | AGREE | Actual: lengths 1-61 valid, 62 and 63 invalid, 64 invalid; `'a'*63 + '.com'` valid. Rules: RFC 1035 2.3.4 "labels 63 octets or less"; RFC 1123 2.1 "MUST handle host names of up to 63 characters". Cause: `hostname.py` lines 27-31 (`{0,59}` and the comment). |
| F-09 | invalid / defect, high | AGREE | Actual: `url('http://[::1]/', private=False)`, `[::ffff:127.0.0.1]`, `[fd00::1]`, `[fe80::1]` all valid; `hostname('2001:4860:4860::8888', private=True)` valid. Docstring quoted correctly. RFC 4291 2.5.3: `0:0:0:0:0:0:0:1` "is called the loopback address"; RFC 4193 3.1: prefix `FC00::/7`. Cause: `hostname.py` lines 131-132 and 138-139; `ipv6('::1', private=False)` fails with "unexpected keyword argument 'private'", i.e. the parameter does not exist. |
| F-10 | invalid / defect | AGREE | Actual: both valid; all eight brand validators accept 4 ASCII digits followed by Arabic-Indic digits. Cause: `card.py` line 35, `int()` accepts Unicode `Nd`. ISO text not available; that a PAN is made of the digits 0-9 could only be confirmed from secondary sources. |
| F-11 | invalid / defect | AGREE | Actual: `'0'`, `'00'`, `'18'`, `'000'` valid. Minimum of 10 (2017) / 8 (before) confirmed from secondary sources only; the clause number could not be confirmed. Both values are far below either minimum. The library cites no card standard, only Luhn. |
| F-12 | invalid / defect | AGREE | Actual: 20 digits valid (also 30 zeros). Maximum of 19 digits confirmed from secondary sources. |
| F-13 | invalid / defect | AGREE | Actual: `-bücher.de` and `bücher-.de` valid, `-bucher.de` invalid. Rule: RFC 5891 4.2.3.1, the string "MUST NOT start or end with a "-" (hyphen)"; RFC 3696 2. `'-bücher.de'.encode('idna')` is `xn---bcher-4ya.de`, cause confirmed (`domain.py` lines 109 and 119-133). `idna.encode('-bücher.de')` raises "Label must not start or end with a hyphen". |
| F-14 | invalid / deviation | AGREE | Actual: netmask and hostmask form valid with `strict=True`. Rule: RFC 4632 3.1, "/" followed by "a decimal value between 0 and 32"; docstring "strictly in CIDR notation". Cause: `ip_address.py` line 91. |
| F-15 | valid / deviation | AGREE | Actual invalid. Rule: RFC 3986 3.2.3 `port = *DIGIT`; 6.2.3 lists `http://example.com:/`. Cause: port regex `[1-9][0-9]{0,3}` etc. Upstream pins an empty port as invalid for `hostname()` (`127.0.0.1:`), which supports "deviation". |
| F-16 | invalid / defect | AGREE | Actual: `%zz`, `%`, `%2` valid in path, query and fragment. Rule: RFC 3986 2.1 `pct-encoded = "%" HEXDIG HEXDIG`. Cause: `url.py` lines 31 and 159. |
| F-17 | invalid / defect | AGREE | Actual: `?a=<b>` and `?a="b"` valid, same characters invalid in path and fragment. Rule: RFC 3986 3.4 `query = *( pchar / "/" / "?" )`. Cause: `url.py` lines 143-150. |
| F-18 | invalid / defect | AGREE | Actual: `<`, `>`, `{`, `^` valid in the user name, `<` and `"` valid in the password. Rule: RFC 3986 3.2.1 `userinfo = *( unreserved / pct-encoded / sub-delims / ":" )`. Cause: `url.py` lines 74-87. |
| F-19 | valid / defect | AGREE | Actual: `http://a:b:c%20d@example.com/` invalid. Cause confirmed (`unquote`, line 81). Title too broad: `%41`, `%40`, `%2F`, `%7F` with two colons are accepted; only octets that decode to a character the user-name regex rejects fail (`%20`, `%22`, `%5C`, `%00`, non-ASCII). |
| F-20 | invalid / defect | AGREE | Actual: `http://[::1%<x>]/` valid. Rule: RFC 3986 3.2.2, the syntax "does not support IPv6 scoped addressing zone identifiers", and `<`, `>` appear in no URI rule. The cited RFC 6874 was obsoleted by RFC 9844 (August 2025), which "reverts the change that it made to the URI syntax"; the verdict holds under both. |
| F-21 | invalid / deviation | **DISAGREE** (cause) | Actual: `file:` and `file://` valid. Rule: RFC 8089 2 `auth-path = [ file-auth ] path-absolute`, `local-path = path-absolute`. Verdict and class right. Cause wrong: `url('file:///<x>')` is invalid (path checked), `url('file://exa mple/x')` is invalid, and `file://example.com/x` goes through the host check. Only the host check is skipped, for an empty or `localhost` authority (`url.py` line 246), and an empty path is never required (line 141). |

### Task 1b: upstream documents

| Document | Recorded state | My verdict | Evidence |
|---|---|---|---|
| `docs/upstream/F-09-private-flag-ipv6.md` (sent, discussion #591) | sent 2026-11-24, open | AGREE | 7 of 7 code examples give exactly the output shown. Docstring quotation exact. Cause right. `SECURITY.md` of the pinned commit does point to the Security category of Discussions. The discussion exists with the same text (created 2026-11-23T17:06:47Z, i.e. 24 November Taiwan time). Not mentioned: PRs #451-#453 (April 2026) proposed a `private` parameter for `ipv6()` and were closed unmerged on 2026-10-10 with an invitation to resubmit one PR. |
| `draft-card-digits-and-length.md` (F-10 to F-12) | not sent | **DISAGREE** with sending as is | 5 of 5 examples reproduce; the two literal strings equal the `translate()` expressions of the register. Part 1 duplicates open issue #567 (2026-11-14, same two digit sets) and open PR #568. No upstream item about the length of `card_number` was found (search for `card_number`), so parts 2 and 3 are new. The ISO sentence could not be confirmed in the standard itself. |
| `draft-hostname-label-63.md` (F-08) | not sent | **DISAGREE** with sending | 5 of 5 examples reproduce; source quotation exact. Duplicates open PR #544 "Accept 62- and 63-character simple hostname labels" (2026-10-23), whose description states the same change. |
| `draft-hostname-brackets.md` (F-05 hostname part, F-07) | not sent | **DISAGREE** with sending | 5 of 5 examples reproduce. Fully covered by open PR #535 "Require exactly one pair of brackets around IP literals" by a maintainer (2026-10-22); its tests contain `[1.2.3.4]:80`, `[example.com]:80`, `[[::1]]:80`, `::1]:80`. The suggested fix is incomplete: `ipv6('::1%]', cidr=False)` is valid (zone id `]`), so "strip one pair, validate as IPv6" would accept `[::1%]]:22`, which master rejects. RFC 1123 2.1 is cited for brackets not being host name characters, but its discussion says the bracket notation for a dotted-decimal number "could be made universal within a host system"; only RFC 3986 decides the `[127.0.0.1]` case. |
| `draft-email-ipv6-literal.md` (F-04) | not sent | **DISAGREE** with sending | 2 of 2 examples reproduce; ABNF quoted correctly. Duplicates open PR #526 "Accept tagged IPv6 email address literals" (2026-10-22); a maintainer commented on the same day that they "would like to merge it". "mail software commonly tolerates it" is unverified. |
| `docs/upstream/README.md` | table of sent and prepared reports | **DISAGREE** (incomplete) | Numbers, dates and states of #582-#587 and #591 are right (all open, 0 comments). Missing: #582/#585 were opened 19 minutes after issue #580 and PR #581 by another contributor on the same regression; #583/#586 repeat the maintainer's PR #535; #584/#587 repeat open PR #538 "Accept case-insensitive URI schemes" (by title). "one-character fix" for F-08 is a two-character change (`59` to `61`). |

Two facts about the pull requests already sent, because the register points to them:

- PR #585 changes `_username_regex` in `url.py` as well. With that class the user names
  `a\"b`, `a\\b` and `a\<b` match (checked by compiling both versions of the regex), so
  `url('http://a\"b@example.com/')` would become valid. PR #581 left `url.py` alone
  "because URL userinfo has different rules". The restored class also allows a backslash
  before control characters %d1-8, 11, 12, 14-31, 127, which `quoted-pairSMTP` excludes.
- PR #586 replaces the strip by `domain_part[1:-1]`. On master
  `email('user@[2001:db8::1%]]', ipv6_address=True)` is invalid; with the change the inner
  text is `2001:db8::1%]`, and `hostname('2001:db8::1%]', skip_ipv4_addr=True,
  may_have_port=False, maybe_simple=False)` is valid. Issue #583 says the inner value "then
  fails the IP check because it still contains a bracket"; for this input that is false.
  PR #535 handles the case with an explicit check.

### Task 2: the 70 LLM tests

"R2 identical" = the statements of the rejected test and of the named accepted test are
equal after `ast.unparse` (checked for all ten). No two accepted tests have identical
bodies. All 57 functions in `tests/llm/` have the same body as their candidate.

| # | Candidate | Recorded | My verdict | Evidence |
|---|---|---|---|---|
| 1 | `card:33.0#a1` | accept | AGREE | `card_number("")` invalid; an empty string has no digits. |
| 2 | `domain:54.1#a1` | accept | **DISAGREE** | Asserts `domain("EXÄMPLE.COM")` valid. RFC 5892 2.2 and 3: unstable under case folding gives DISALLOWED; RFC 5894 4.2: "uppercase characters ... are prohibited as IDNA input". `idna.encode('EXÄMPLE.COM')` raises `InvalidCodepoint`; only IDNA 2003 mapping accepts it. Open question "IDNA edition" in `docs/strategy/domain.md`. Should be R4. |
| 3 | `domain:60.2#a1` | accept | AGREE | Docstring: `rfc_1034` "Allows optional trailing dot"; default off (same as DM-EP-24). |
| 4 | `domain:60.3#a1` | accept | AGREE | RFC 3696 2 (letters, digits, hyphen only); docstring: `rfc_2782` "Allows optional underscores". |
| 5 | `domain:95.0#a1` | accept | AGREE | `domain("")` invalid; no label. |
| 6 | `domain:101.0#a1` | reject R4 | AGREE | `example.1X`: RFC 1123 2.1 says the highest-level label "will be alphabetic", RFC 3696 2 only "not be all-numeric". Same open question in the domain strategy. |
| 7 | `domain:110.0#a1` | accept | AGREE | The value has 254 characters (asserted in the test) = 256 octets on the wire; RFC 1035 2.3.4 "names 255 octets or less". |
| 8 | `domain:116.1#a1` | accept | AGREE | `COMX` is not in `_tld.txt` (grep); docstring: "Restrict domain to TLDs allowed by IANA". |
| 9 | `domain:116.4#a1` | accept | **DISAGREE** | Asserts `domain("com", consider_tld=True)` invalid because "a single-label name is not a valid domain". RFC 1034 3.1: a domain name is "the list of the labels on the path from the node to the root"; `com` is one. `docs/strategy/domain.md` lists single-label names as an open question and the specification track does not assert them. Should be R4. |
| 10 | `email:19.0#a1` | accept | AGREE | RFC 5321 4.1.2 `Domain = sub-domain *("." sub-domain)` (no trailing dot); second assertion from the docstring of `rfc_1034`. |
| 11 | `email:20.0#a1` | accept | AGREE | Default: RFC 5321 4.1.2 "the underscore character is not permitted". The second assertion (valid with `rfc_2782=True`) rests on the docstring only; RFC 5321 has no such exception. |
| 12 | `email:63.0#a1` | accept | AGREE | RFC 5321 4.5.3.1.1: local-part maximum "64 octets". |
| 13 | `email:63.2#a1` | accept | **UNSURE** | Asserts `user@` + 253 characters valid: an address of 258 characters. RFC 5321 4.5.3.1.3: path at most "256 octets (including the punctuation ...)", i.e. an address of 254. Open question "Total length" in `docs/strategy/email.md`. |
| 14 | `email:67.0#a1` | accept | AGREE | RFC 5321 4.1.3 `IPv4-address-literal = Snum 3("." Snum)` inside one bracket pair. |
| 15 | `email:68.0#a1` | reject R2 | AGREE | R2 identical to `email:67.0#a1`. |
| 16 | `email:68.1#a1` | reject R2 | AGREE | R2 identical to `email:67.0#a1`. |
| 17 | `email:68.2#a1` | accept | AGREE | `address-literal` needs both `[` and `]`. |
| 18 | `email:70.0#a1` | accept | AGREE | `X192.168.0.1` is not `Snum 3("." Snum)` and has no tag. |
| 19 | `email:70.1#a2` | accept | **DISAGREE** | First assertion: `email("user@[2001:db8::1]", ipv6_address=True) is True`. RFC 5321 4.1.3: `IPv6-address-literal = "IPv6:" IPv6-addr`. The second assertion (`...::X]` invalid) is right. |
| 20 | `email:70.2#a1` | reject R2 | AGREE | R2 identical to `email:67.0#a1`. |
| 21 | `email:72.0#a1` | accept | AGREE | An IPv4 address is a mail domain only as a bracketed literal (RFC 5321 4.1.3); as a name its top label is numeric (RFC 1123 2.1). |
| 22 | `email:78.0#a1` | accept | **DISAGREE** | Only assertion: the untagged literal is valid, with a docstring that cites RFC 5321. Same rule as #19. |
| 23 | `email:80.0#a1` | accept | AGREE | `Mailbox = Local-part "@" ( Domain / address-literal )`; `:` is not in `sub-domain`. |
| 24 | `hostname:30.1#a1` | accept | AGREE | RFC 952: "No distinction is made between upper and lower case". |
| 25 | `hostname:62.0#a1` | accept | AGREE | Docstring: `rfc_1034` "Allow trailing dot"; default off (HN-EP-23). |
| 26 | `hostname:124.0#a1` | accept | AGREE | `*` is not a letter, digit or hyphen (RFC 952). |
| 27 | `hostname:124.1#a1` | accept | AGREE | Docstring of `rfc_1034`; changelog 0.36.0 "Accept a trailing dot on simple hostnames". Note: `x.` is a one-character name; RFC 1035 2.3.1 allows it (`<label> ::= <letter> [ ... ]`), RFC 952 says single character names "are not allowed"; the hostname strategy decides for RFC 1035 (HN-BV-01). |
| 28 | `hostname:131.0#a1` | accept | AGREE | `*` in the host part; a valid port does not repair it. |
| 29 | `hostname:131.1#a1` | accept | AGREE | `/` belongs to no host rule (RFC 3986 3.2.2). |
| 30 | `hostname:132.1#a1` | accept | AGREE | Same; `IPv6address` has no prefix length. |
| 31 | `hostname:138.1#a1` | accept | AGREE | Same as #29 without port. |
| 32 | `hostname:139.1#a1` | accept | AGREE | Same as #30 without port. |
| 33 | `ip_address:33.0#a1` | accept | AGREE | RFC 1918 3: `172.16.0.0 - 172.31.255.255 (172.16/12 prefix)`; docstring of `private`. |
| 34 | `ip_address:86.0#a1` | accept | AGREE | `ipv4("")` invalid. |
| 35 | `ip_address:98.3#a1` | accept | AGREE | Docstring of `host_bit`: an error only "If `False` and host bits ... are set". |
| 36 | `ip_address:131.0#a1` | accept | AGREE | `ipv6("")` invalid. |
| 37 | `url:20.1#a1` | reject R1 | AGREE | `userinfo = *( unreserved / pct-encoded / sub-delims / ":" )`; `ā` is in none. R4 would fit too (the url strategy lists IRI scope as an open question); the rejection stands either way. |
| 38 | `url:51.0#a1` | accept | AGREE | `ftps://foo.bar/baz` matches `URI = scheme ":" hier-part ...`, `scheme = ALPHA *( ALPHA / DIGIT / "+" / "-" / "." )`. The docstring does not list the schemes. |
| 39 | `url:52.0#a1` | accept | AGREE | `git://github.com/user/repo.git`, same rule. |
| 40 | `url:55.0#a1` | accept | AGREE | `irc://irc.example.com/channel`, same rule. |
| 41 | `url:56.0#a1` | accept | AGREE | `rtmp://...`, same rule. |
| 42 | `url:57.0#a1` | accept | AGREE | `rtmps://...`, same rule. |
| 43 | `url:58.0#a1` | accept | AGREE | `rtsp://media.example.com:554/stream`, same rule; port in range. |
| 44 | `url:59.0#a1` | accept | AGREE | `sftp://...`, same rule. |
| 45 | `url:60.0#a1` | accept | AGREE | `ssh://git@example.com/repo.git`; `git` is valid userinfo. |
| 46 | `url:61.0#a1` | accept | AGREE | `telnet://example.com:23`, same rule; empty path allowed (`path-abempty`). |
| 47 | `url:65.0#a1` | accept | AGREE | `URI = scheme ":" hier-part`; `//example.com/path` is a relative reference (RFC 3986 4.2). |
| 48 | `url:71.5#a1` | accept | AGREE | Docstring of `skip_ipv6_addr`. |
| 49 | `url:76.0#a1` | accept | AGREE | `"` is not in `userinfo`. |
| 50 | `url:77.0#a1` | accept | AGREE | `authority = [ userinfo "@" ] host [ ":" port ]` and `userinfo = *( ... )`: zero length is allowed. RFC 9110 4.2.4 deprecates userinfo in http URIs but keeps `http-URI = "http" "://" authority ...`. Same as URL-EP-07. |
| 51 | `url:78.0#a1` | accept | AGREE | A backslash appears in no URI rule. |
| 52 | `url:78.1#a1` | accept | AGREE | `%20` is `pct-encoded`. |
| 53 | `url:78.2#a1` | accept | AGREE | `"` is not in `userinfo`. |
| 54 | `url:82.0#a1` | reject R2 | AGREE | R2 identical to `url:78.0#a1`. |
| 55 | `url:82.1#a1` | reject R1 | AGREE | Same rule as #37 (`ä` in the password). |
| 56 | `url:87.0#a1` | accept | AGREE | `"` is not in `userinfo`. |
| 57 | `url:102.1#a1` | accept | AGREE | `@` is in neither `userinfo` nor `reg-name`. |
| 58 | `url:102.3#a1` | reject R2 | AGREE | R2 identical to `url:102.1#a1`. |
| 59 | `url:102.4#a1` | reject R2 | AGREE | R2 identical to `url:102.1#a1`. |
| 60 | `url:124.0#a2` | accept | AGREE | `IP-literal = "[" ( IPv6address / IPvFuture ) "]"` with userinfo and port. |
| 61 | `url:124.1#a2` | accept | AGREE | Same without port. |
| 62 | `url:124.2#a2` | reject R2 | AGREE | R2 identical to `url:124.0#a2`. |
| 63 | `url:125.1#a1` | accept | AGREE | Same rule; not an exact duplicate of #61 (different path). |
| 64 | `url:125.2#a1` | reject R2 | AGREE | R2 identical to `url:125.1#a1`. |
| 65 | `url:150.0#a1` | accept | AGREE | `"` is not a `pchar`. |
| 66 | `url:150.1#a1` | reject R2 | AGREE | R2 identical to `url:150.0#a1`. |
| 67 | `url:158.0#a1` | accept | AGREE | `"` is not a `pchar`. |
| 68 | `url:158.1#a1` | reject R2 | AGREE | R2 identical to `url:158.0#a1`. |
| 69 | `url:172.0#a1` | accept | AGREE | Docstring of `simple_host` (URL-DT-01). RFC 3986 alone would accept the reg-name `foobar`; the verdict follows the flag. |
| 70 | `url:177.0#a1` | accept | AGREE | Docstring of `rfc_2782` (URL-DT-15); RFC 3986 3.2.2 refers DNS names to RFC 1034 3.5 and RFC 1123 2.1. |

Effect of rejecting #2, #9, #19, #22, computed from `results/killmatrix.json` (not re-run):
the LLM track would no longer kill `domain:54.1`, `domain:116.4`, `email:70.1` and
`email:78.0` (65 to 61 kills); `domain:54.1` and `email:70.1` would be killed by neither
track. Rejecting #13 as well would cost the LLM track `email:63.2`.

### Task 3: traceability of the test design

Output of `trace.py`. "No pytest id mentions it" = no collected test id contains the
design id followed by a non-digit.

| Module | Design ids (EP / BV / DT / PB) | Collected test ids | Design ids no pytest id mentions | ... id only in a docstring or comment | ... id nowhere in the test file | Test ids without a design id |
|---|---|---|---|---|---|---|
| email | 53 (27 / 10 / 10 / 6) | 151 | 9 | 6 (EM-PB-01 to 06) | 3 (EM-EP-01, EM-EP-14, EM-EP-20) | 6 |
| url | 71 (35 / 9 / 17 / 10) | 156 | 10 | 10 (URL-PB-01 to 10) | 0 | 10 |
| hostname | 60 (26 / 11 / 18 / 5) | 151 | 9 | 5 (HN-PB-01 to 05) | 4 (HN-EP-01, 05, 10, 26) | 5 |
| domain | 57 (30 / 11 / 9 / 7) | 124 | 15 | 8 (DM-BV-10, DM-PB-01 to 07) | 7 (DM-EP-01, 04, 05, 16, 18, 19, 26) | 8 |
| ip_address | 67 (28 / 21 / 9 / 9) | 150 | 11 | 9 (IP-PB-01 to 09) | 2 (IP-EP-01, IP-EP-18) | 9 |
| card | 54 (22 / 25 / 0 / 7) | 132 | 6 | 6 (CD-PB-01 to 04, 06, 07) | 0 | 6 |
| Total | 362 | 864 | 60 | 44 | 16 | 44 |

- No test id carries a design id that is missing from the tables.
- The 44 test ids without a design id are the unparametrized functions (43 property tests
  and `test_returns_failed_validation_on_second_trailing_dot`). Their row is named in the
  docstring (url, domain, ip_address, card) or in a comment above the function (email,
  hostname), so a failure of one of them does not show the design id in its test id.
- The 16 ids that appear nowhere in the test files are explained by the tables: 15 rows
  are marked "yes" in the column "Covered by upstream?" and left to the upstream suite, and
  EM-EP-20 says "tested as EM-DT-07" (it is: `EM-DT-07-ipv4`). I checked four of the 15
  in the upstream tests: `11.com`, `a.123`, `[::1]:22`, `ubuntu-pc:443` are there.

Rows read against the test code:

| Row | What the row says | Verdict | What the test with that id does |
|---|---|---|---|
| CD-BV-01 | minimum length: 10 in, 7 out (BUG-CARD-2) | AGREE | `CD-BV-01-in-10` = `4012888881` (10 digits, Luhn-valid) accepted; `CD-BV-01-out-7` = `4012886` (7, Luhn-valid) strict xfail. 8 and 9 are not asserted, as the open question says; so this limit has two values, not three. |
| CD-BV-02 | maximum 19 in, 20 out (BUG-CARD-3) | AGREE | 19 digits accepted; 20 digits Luhn-valid, strict xfail. |
| CD-BV-03 | check digit wraps modulo 10: `...5101`, `...5109` invalid | AGREE | Both values fail my Luhn function and are asserted invalid. |
| CD-BV-07 | Mastercard 2221-2720; 2220 and 2721 outside | AGREE | Four values with these prefixes, 16 digits, Luhn-valid; inside accepted, outside rejected. |
| CD-BV-13 | UnionPay length 16, lower side only: 15 | AGREE | `620000000000000` (15 digits, Luhn-valid) rejected by `unionpay`. |
| CD-BV-15 | Diners 36; 35 and 37 with 14 digits outside | AGREE | `35000000000009`, `37000000000007`: 14 digits, Luhn-valid, rejected. |
| CD-BV-16 | Diners 38-39; 37 (16 digits) and 40 outside | AGREE | `3700000000000007` (16) and `40000000000002` (14), Luhn-valid, rejected. |
| CD-BV-17 | Diners length 14 or 16; 13, 15, 17 outside | AGREE | Three `36...` values of 13, 15 and 17 digits, Luhn-valid, rejected. |
| CD-EP-10 | non-ASCII digits alone, mixed, after the ASCII prefix in visa / amex / mir | AGREE | Six cases (fullwidth, Arabic-Indic, last digit fullwidth, three brands), all strict xfail BUG-CARD-1. |
| CD-EP-22 | Diners prefix x length: 30x14, 36x16, 38x14, 38x16, 39x14, 39x16 | AGREE | Six values with exactly these prefixes and lengths, Luhn-valid, accepted. |
| DM-BV-02 | middle label 1 and 63 valid, 64 invalid | AGREE | `www.a.com`, `www.` + 63 x `b` + `.com` valid; 64 invalid. |
| DM-BV-04 | `_` + 62 valid, `_` + 63 invalid under `rfc_2782` | AGREE | Recomputed: valid / invalid. |
| DM-BV-05 | 57 x `ü` = 63 encoded, 58 x `ü` = 64 | AGREE | Recomputed: A-label lengths 63 and 64; valid / invalid. |
| DM-BV-06 | 63.63.63.61 = 253 valid, 63.63.63.62 = 254 invalid | AGREE | Recomputed lengths 253 and 254; valid / invalid. |
| DM-BV-07 | same with `rfc_1034`, dot not counted | AGREE | 253 + `.` valid, 254 + `.` invalid. |
| DM-BV-08 | 126 labels = 253 valid, 127 labels = 254 invalid | AGREE | `"a." * 125 + "com"` (253 characters, 126 labels) valid; `"a." * 126 + "ab"` (254, 127 labels) invalid. Remark: the limit tested is the length; 127 one-character labels are 253 characters and legal in the DNS (the library rejects that name only because of its one-letter top label). |
| DM-BV-09 | IDN, 235 / 236 raw characters, 253 / 254 encoded | AGREE | Recomputed: raw 235, encoded 253, valid; raw 236, encoded 254, invalid. |
| DM-BV-11 | first and last entry of the IANA list valid | AGREE | Read from `_tld.txt` at run time: `AAA` and `ZW`; both used in lower case with `consider_tld=True`. |
| DM-EP-28 | listed IDN TLD as U-label (upper case, RTL, Han) valid | AGREE | `ПРИМЕР.РФ`, the Arabic name and `交通大學.台灣` with `consider_tld=True`. Remark: the upper-case case has the same IDNA 2008 problem as LLM test #2 (`idna.encode('ПРИМЕР.РФ')` raises `InvalidCodepoint`). |
| DM-DT-04, DM-DT-08 | B valid only in rules 04 and 08, C only in rule 04 | AGREE | Valid: `DM-DT-04-listed`, `DM-DT-08-listed`, `DM-DT-04-unlisted`; invalid: B in rules 01-03 and 05-07, C in rules 01-03 and 05-08, each with the flag values of its row. |

In addition, every literal value of `test_spec_card.py` (113 cases) was recomputed: prefix
and length agree with the id, every "outside" value and every length case is Luhn-valid,
every "wrong check digit" value is Luhn-invalid. No mismatch.

### The three numbers

| Number | Recorded | My verdict | Evidence |
|---|---|---|---|
| 864 specification-based cases, 66 strict xfails | `results/report_numbers.json`, README | AGREE | Collected 151 + 156 + 151 + 124 + 150 + 132 = 864; run: 798 passed, 66 xfailed; all 27 `xfail` markers have `strict=True`; the 66 map to all 26 raw tags and all 21 findings. |
| 57 accepted LLM tests | README, `llm/REVIEW.md` | AGREE | 70 candidates with F3, 57 accept and 13 reject (10 R2, 2 R1, 1 R4) in `llm/review.json`; 57 functions in `tests/llm/`, 57 passed. (The number changes if the proposals below are taken.) |
| 21 findings = 16 defects + 5 deviations | `docs/findings.json`, README | AGREE | Counted: 16 `defect`, 5 `deviation` (F-02, F-03, F-14, F-15, F-21). (Depends on the class question F-02 / F-04.) |

## Disagreements and proposed changes

**D-1. F-01 lists `url` as an affected module (DISAGREE).**
`docs/findings.json`, F-01: change `"modules": ["email", "url"]` to `["email"]` and add to
the cause "the same line was changed in `url.py`, where it has no effect that contradicts
RFC 3986"; regenerate `docs/findings.md`. `report/report.md`, table in "Upstream
contributions": the change of PR #585 is described as restoring the class "in `email` and
`url`"; say that the `url` part is being withdrawn. Upstream: comment on PR #585 that the
`url.py` hunk should be dropped (it makes `url()` accept a backslash and a double quote in
the user name, the opposite of F-18), and that the PR overlaps #580 / #581. Why: RFC 3986
3.2.1 has no quoted pair, and a fix must not loosen a second validator.

**D-2. F-21 cause is wrong (DISAGREE).**
`docs/findings.json`, F-21 `cause`: replace "for the file scheme only the scheme is
checked" by "for a `file` URL whose authority is empty or `localhost` the host check is
skipped, and an empty path is never required (`_validate_optionals` only checks a path that
is present)". Why: `url('file:///<x>')` and `url('file://exa mple/x')` are invalid, so
other checks do run.

**D-3. F-04 and F-02 have the same origin but different classes (UNSURE).**
`docs/findings.json`, F-04 `cause`: add "inherited from Django's validator, whose
`literal_regex` only matches `[A-F0-9:.]`". Then apply the definition the same way to both:
either "inherited" makes a deviation (F-04 becomes a deviation: 15 + 6), or it does not
(F-02 becomes a defect: 17 + 4). I prefer the second: inheritance is a cause, not a
decision, and a maintainer has already agreed to fix F-04 (PR #526), whereas for F-03 there
is an explicit refusal. The counts in `README.md`, `report/report.md` and
`results/report_numbers.json` follow.

**D-4. F-06 specifies "valid" for an address that is over the path limit (UNSURE).**
`docs/findings.json`, F-06: add to the reference that the address is 259 characters and
exceeds RFC 5321 4.5.3.1.3 (an open question in `docs/strategy/email.md`), and reword the
title to what is certain: "`email()` counts the root dot against its 253-character limit;
`domain()` and `hostname()` do not". Either keep it as an inconsistency (class deviation)
or resolve the open question first. Do not report it upstream as "a valid address is
rejected". `llm/review_decisions.py`, note of `email:63.3#a2` ("the original contradicts
RFC 1035 (finding F-06)") should be reworded accordingly. Why: the project's rule is that
a finding is recorded only when the standard is unambiguous.

**D-5. The four drafts duplicate open upstream items (DISAGREE with sending).**
`docs/upstream/README.md`, section "Prepared, not sent": replace the plan by what is
left to do.
- `draft-hostname-label-63.md`: do not send; PR #544 is open.
- `draft-hostname-brackets.md`: do not send; PR #535 is open and covers every example.
- `draft-email-ipv6-literal.md`: do not send; PR #526 is open and approved in principle.
- `draft-card-digits-and-length.md`: remove part 1 (issue #567, PR #568) and send only the
  length question (F-11, F-12), with the ISO statement marked as taken from secondary
  sources, or post it as a comment on #567.
- Remove "mail software commonly tolerates it" or replace it by what was verified
  (Django's validator accepts only the untagged form).
`report/report.md`, last sentence of "Upstream contributions" ("the next four reports are
drafted ... and will be sent"): rewrite. Why: a duplicate report costs the maintainers
time and the drafts do not mention the existing items.

**D-6. `docs/upstream/README.md` does not say that the reports already sent overlap older
items, and PR #586 has a regression (DISAGREE, incomplete).**
Add a column or note: #582/#585 overlap #580/#581 (opened 19 minutes earlier), #583/#586
overlap PR #535 (2026-10-22), #584/#587 overlap PR #538 (2026-10-22). Upstream: correct
issue #583 (the sentence about the inner value failing the IP check) and either add the
inner-bracket check to PR #586 or close it in favour of #535. `report/report.md`, "Defects
found" and "Upstream contributions": say that F-01, F-04, F-05, F-07, F-08 and F-10 were
already known upstream when this run found them, and that the IPv6 side of `private` had
been proposed in PRs #451-#453; the sentence "a combination the flag's author evidently
never tried" should go.

**D-7. LLM tests `email:70.1#a2` and `email:78.0#a1` should be rejected (DISAGREE).**
`llm/review_decisions.py`, `REJECT`: add both with code R1 and a note such as "asserts that
the untagged literal `[2001:db8::1]` is valid; RFC 5321 4.1.3 requires the `IPv6:` tag
(finding F-04)". Why: `docs/strategy/email.md` makes the RFC 5321 `Mailbox` the reference
where the two mail RFCs differ, the F-04 draft itself says the untagged form "is not in
the grammar", and `domain:101.0` was rejected for a disagreement between two RFCs of the
same kind. If the team prefers to treat it as open (RFC 5322 3.4.1 `domain-literal` allows
it), the code is R4; in both cases the tests should not be accepted. The same assertion is
in the specification track (EM-EP-21a-c, EM-DT-08-ipv6, EM-PB-04); the open question in
`docs/strategy/email.md` ("The tests follow the docstring and accept it") should be
decided the same way, because the docstring does not mention the form of the literal.

**D-8. LLM test `domain:54.1#a1` should be rejected as R4 (DISAGREE).**
`llm/review_decisions.py`, `REJECT`: add with a note such as "asserts that an upper-case
U-label is valid; IDNA 2003 maps it, IDNA 2008 disallows upper-case input (RFC 5892 2.2,
RFC 5894 4.2); open question 'IDNA edition'". Why: the project uses RFC 5891 for F-13 and
RFC 5892 DISALLOWED for DM-EP-17, so it cannot rely on IDNA 2003 mapping here. The same
applies to the specification case `DM-EP-28-upper-cyrillic`.

**D-9. LLM test `domain:116.4#a1` should be rejected as R4 (DISAGREE).**
`llm/review_decisions.py`, `REJECT`: add with a note such as "asserts that the single
label `com` is not a domain; RFC 1034 3.1 allows single-label names, the docstring is
silent (open question in docs/strategy/domain.md)". Why: the specification track
deliberately does not assert this.

**D-10. LLM test `email:63.2#a1` (UNSURE).**
Either reject as R4 ("asserts that a 258-character address is valid; RFC 5321 4.5.3.1.3,
open question 'Total length'") or keep it and record in `llm/review_decisions.py` why the
path limit is not applied. The same value is in the specification track (EM-BV-05,
EM-BV-06). Decide together with D-4.

After D-7 to D-10: rerun `python llm/review_decisions.py` and the assembly, kill matrix and
report steps; `tests/llm/` would hold 53 (or 52) tests, 17 (or 18) rejections, and the
LLM-track kill count drops by 4 (or 5), see the note under the Task 2 table.

**Minor corrections to items marked AGREE**

- F-07, `docs/findings.json` title: "Brackets around something that is not an IP address"
  does not fit `hostname('[127.0.0.1]:80')`. Suggested: "Brackets are accepted around a
  host that is not an IPv6 address (`hostname`) or not an address literal (`email`)".
- F-19, title: "Percent-encoded userinfo is rejected once it contains two or more colons"
  is too broad. Suggested: "With two or more colons, percent-encoded octets that decode to
  a space, a quote, a backslash or a non-ASCII character are rejected in the userinfo".
- F-20, reference, and `docs/strategy/url.md` (open question on zone identifiers): RFC
  6874 was obsoleted by RFC 9844 in August 2025. Cite RFC 3986 3.2.2 as the rule and
  mention RFC 9844. Upstream PR #537 deals with zone identifiers in `ipv6()` and keeps
  `hostname("[fe80::1%eth0]:22")` valid, which matters for the wording of a later report.
- F-10 to F-12, references in `docs/findings.json` and the quotations in
  `docs/strategy/card.md`: state the source that was actually read (free preview of the
  foreword and clause 3, or a secondary source). The definition of a finding in
  `docs/findings.json` and in the README ("the standard it cites") does not fit `card`:
  the library cites only a Luhn implementation; say that ISO/IEC 7812-1 was chosen by the
  team as the reference.
- F-09, `docs/findings.json` `upstream` field: add "earlier PRs #451-#453 closed unmerged".
- `docs/upstream/README.md`: "one-character fix" should be "two-character fix".
- `docs/strategy/00-general.md`, "Test case design and traceability": add that property
  tests carry their id in the docstring or in a comment, not in the pytest id (44 test ids).
- `pipeline/llm_stats.py`, `findings_reported`: counts findings whose `upstream` text
  contains "issue #", which gives 2 and leaves out F-09 (raised as a discussion).
