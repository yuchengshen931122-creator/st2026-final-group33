# Checks of 曾彥熹's part of the review (2026-12-04)

**Who did what.** 曾彥熹 asked for the part of the review that the team guide
(`docs/TEAM_REVIEW.zh-TW.md`, section 2) assigns to the strategy, specification-test and
upstream role to be completed, in a Claude Code session on the group leader's computer.
The checks below were carried out by Claude Code (Claude Opus 5.5); the reading of design
rows against tests (part 3) was delegated to one sub-agent of that session. **No item
here was checked by hand by a team member**, and nothing is signed in a member's name. A
member who confirms items personally should record that separately, under their own
account, as the guide says.

Scope: the 21 findings against the text of the standards; the review decisions on the
LLM tests; traceability of the test design for the four modules that no earlier review
had read row by row (`email`, `url`, `hostname`, `ip_address`); the state of the upstream
pull requests. Repository state: `main` at c8629d1.

## Summary

| Part | Checked | Agree | Disagree | Unsure | Changed in this pull request |
|---|---|---|---|---|---|
| 1. Findings F-01 to F-21 | 21 | 18 | 0 | 3 (ISO text not available) | none |
| 2. LLM review decisions | 27 (17 rejections, 10 acceptances) | 27 | 0 | 0 | none |
| 3. Design rows read against tests | 32 rows, 4 modules | 29 | 0 | 3 | 6 documentation fixes |
| 4. Upstream | 3 pull requests, 1 discussion | – | – | – | a follow-up commit and two replies prepared, not posted |

No check changed a verdict, a test result or a number in the report.

## 1. Findings against the standards

`python -m pipeline.findings`: all 21 findings reproduce on the pinned commit (each has at
least one expression whose actual verdict differs from the specified one; the others are
controls). The reference of every finding was looked up in the RFC text from
rfc-editor.org:

| Finding | Rule found in the text | Verdict |
|---|---|---|
| F-01 | RFC 5321 4.1.2 `quoted-pairSMTP = %d92 %d32-126` (`"` is %d34) | agree |
| F-02 | RFC 5321 4.1.2 `qtextSMTP = %d32-33 / %d35-91 / %d93-126` (space is %d32) | agree |
| F-03 | same rule; `@` is %d64, inside %d35-91 | agree; deviation (upstream decision, PR #515) |
| F-04 | RFC 5321 4.1.3 `IPv6-address-literal = "IPv6:" IPv6-addr` | agree |
| F-05 | RFC 5321 4.1.2 `address-literal = "[" ( ... ) "]"`; RFC 3986 3.2.2 `IP-literal = "[" ( IPv6address / IPvFuture ) "]"` | agree |
| F-06 | RFC 1035 2.3.4 "names 255 octets or less"; RFC 5321 4.5.3.1 calls its sizes minimums every implementation "MUST be able to receive" | agree (inconsistency between `email()` with and without the dot, as now worded) |
| F-07 | RFC 5321 4.1.3 (an address literal holds an address or a tagged general literal); RFC 3986 3.2.2 (brackets enclose IPv6 or IPvFuture only) | agree |
| F-08 | RFC 1035 2.3.4 "labels 63 octets or less" | agree |
| F-09 | docstring of `private`; RFC 4291 2.5.3 "0:0:0:0:0:0:0:1 is called the loopback address"; RFC 4193 `FC00::/7` | agree |
| F-10 to F-12 | ISO/IEC 7812-1 is not freely available | unsure: not checkable here, as the register says |
| F-13 | RFC 5891 4.2.3.1 "MUST NOT start or end with a "-" (hyphen)" | agree |
| F-14 | RFC 4632 3.1 "followed by the "/" (slash) character, followed by a decimal value between 0 and 32" | agree; deviation (delegation to `ipaddress`) |
| F-15 | RFC 3986 3.2.3 `port = *DIGIT`; 6.2.3 lists `http://example.com:/` | agree; deviation |
| F-16 | RFC 3986 2.1 `pct-encoded = "%" HEXDIG HEXDIG` | agree |
| F-17 | RFC 3986 3.4 `query = *( pchar / "/" / "?" )` | agree |
| F-18, F-19 | RFC 3986 3.2.1 `userinfo = *( unreserved / pct-encoded / sub-delims / ":" )` | agree |
| F-20 | RFC 3986 3.2.2: the syntax "does not support IPv6 scoped addressing zone identifiers"; RFC 9844 obsoletes RFC 6874 | agree |
| F-21 | RFC 8089 2 `auth-path = [ file-auth ] path-absolute`, `local-path = path-absolute` | agree; deviation (host check skipped on purpose) |

## 2. Review decisions on the LLM tests

- **10 rejections as duplicates (R2):** for each, the statements of the rejected test and
  of the accepted test it is said to duplicate were compared after `ast.unparse`: 10 of 10
  identical, and each referenced test is accepted.
- **4 rejections as contradicting the standard (R1):** `url:20.1#a1` and `url:82.1#a1`
  assert raw non-ASCII characters in the userinfo valid (RFC 3986 3.2.1 has no non-ASCII
  character in `userinfo`); `email:70.1#a2` and `email:78.0#a1` assert the untagged literal
  `[2001:db8::1]` valid (RFC 5321 4.1.3 requires `IPv6:`). Agree.
- **3 rejections as open questions (R4):** `domain:101.0#a1` (TLD `1X`), `domain:54.1#a1`
  (upper-case U-label, IDNA 2003 against IDNA 2008), `domain:116.4#a1` (single label
  `com`). Each matches an open question of `docs/strategy/domain.md`. Agree.
- **10 accepted tests**, drawn from the 53 with `random.Random(20261204)`:
  `card:33.0`, `domain:116.1`, `email:19.0`, `email:68.2`, `email:72.0`, `hostname:138.1`,
  `url:125.1`, `url:56.0`, `url:58.0`, `url:60.0`. Each asserts what the docstring or the
  RFC says (empty card number; `COMX` not an IANA TLD; trailing dot only with `rfc_1034`;
  both brackets required; an IP address as a mail domain only as a literal; no `/` in a
  host; userinfo with a bracketed IPv6 host; generic scheme syntax for `rtmp`, `rtsp`,
  `ssh`). Agree with all ten.

## 3. Design rows against tests (`email`, `url`, `hostname`, `ip_address`)

**Mechanical check.** Every design id is reached by a test id, or by a docstring or
comment for property tests, except rows that are marked as covered upstream (8, each
confirmed in the upstream tests) and `EM-EP-20`, which was not marked so and is now named
in a comment next to its test. No test id lacks a design row. All 57 strict xfails of the
four modules carry a BUG id that exists in the module's findings table.

**Rows read.** 8 rows per module, every k-th EP, BV and DT row in document order
(k = 5, 7, 6, 7). For each: inputs as described, expected verdict as in the row, the
cited rule quoted from the standard, and the input run against the library (where the
library disagrees, the case is a strict xfail with the matching tag; 9 such cases in the
sample, all tagged correctly). Result: 29 agree, 3 unsure (URL-EP-28, HN-BV-04, IP-BV-14).

**Problems found and what was done.**

| # | Where | Problem | Done |
|---|---|---|---|
| 1 | URL-BV-06, URL-BV-07 | the "above" cases share a test with URL-BV-08 and run with `simple_host=True`; the "on" cases run without | row says so (the library gives the same verdict without the flag) |
| 2 | EM-BV-08 | the "just inside" value is `user@a` (length 1), not 62; length 62 is never tested | **proposed, not done**: add 62 as another strict xfail of BUG-EMAIL-8; changes the test counts |
| 3 | EM-EP-24, EM-BV-10 | invalid IPv6 literals are untagged, so they are also invalid for lacking the tag | rows say the untagged form is used on purpose, to reach the IPv6 parser |
| 4 | HN-BV-04, HN-PB-01 against URL-PB-01 and url.md | port 0 is asserted invalid in `hostname` but left open in `url`; RFC 3986 `port = *DIGIT` allows it | **proposed, not done**: one rule for both modules (upstream intent in both, or an open question in both); needs a team decision |
| 5 | IP-BV-14, IP-PB-05 | 240.0.0.0 (class E) asserted private without a source, while other special-purpose blocks are left open | **proposed, not done**: treat class E like those blocks, or give the reason; needs a team decision |
| 6 | IP-EP-28 | `/64` is an empty address, not a malformed prefix | row names it |
| 7 | URL-EP-28 | the strict verdict comes from `parse_qs`, not from RFC 3986 | row says the verdict is implementation-defined |
| 8 | EM-EP-20 | not traceable from the tests | id named in a comment next to `EM-DT-07-ipv4` |
| 9 | EM-EP-22 | expected "valid" without the BUG-EMAIL-4 tag; same input as EM-DT-08-ipv6 | tag and note added |
| 10 | URL-EP-14, URL-EP-07 | "with one bracket" but only the missing `[` is tested; RFC 9110 4.2.4 on userinfo in `http` URLs not mentioned | row wording fixed; open question added |

Problems 2, 4 and 5 would change test cases or verdicts, and with them the numbers in the
report, so they are left to the team.

## 4. Upstream

State on 2026-12-04 (`docs/upstream/review-replies.md` has the details): upstream `master`
has not moved since 22786cc and nothing has been merged; no maintainer has reviewed #592,
#593 or #594. Another contributor reviewed #592 and #594, agreed with both, and on #592
suggested test rows that pin the IPv6 documentation range `2001:db8::/32` as public. That
follow-up is prepared on the local branch (`docs/upstream/prepared/01b-ipv6-documentation-ranges.patch`,
upstream's checks pass, 1,623 tests), with a reply; neither is pushed or posted, because
both act under the group leader's GitHub account.

## Not checked

- ISO/IEC 7812-1 itself (F-10 to F-12).
- Rows outside the 32 sampled; the strength of the property-test generators; "partly"
  claims in the column "Covered by upstream?".
- The report PDF and the slides were not rebuilt: Appendix B of the report shows the
  design documents as they were before this change until the next build.
