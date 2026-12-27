<div class="titleblock">
<div class="course">Software Testing 2026 · Final Project Report</div>
<div class="title">Mutation-Guided LLM Test Generation for the <code>validators</code> Python Library</div>
<div class="subtitle">Specification-based tests and LLM-generated tests on six modules of an open-source library</div>
<div class="meta">
<div class="k">Group</div><div>Group33</div>
<div class="k">Members</div><div>{{members}}</div>
<div class="k">Category</div><div>1 · Open Source Testing Contribution, with the AI-Assisted Software Testing theme</div>
<div class="k">Target</div><div>python-validators/validators, commit <code>22786cc</code> (release 0.36.0)</div>
<div class="k">Repository</div><div>https://github.com/yuchengshen931122-creator/st2026-final-group33</div>
</div>
</div>

<div class="abstract" markdown="1">

**Executive summary.** Applications use the Python library `validators` to check e-mail
addresses, URLs, host names and card numbers, so a wrong verdict can lock out a user or
let a server contact an internal address. We measured its test suite with mutation
testing (mutmut, {{lib_mutants}} mutants) and added tests to six of its modules in two
independent ways. The **specification track** derives tests from the docstrings and
the RFCs with equivalence partitioning, boundary value analysis, decision tables and
property-based testing ({{spec_cases}} test cases). The **LLM track** gives a language
model one surviving mutant at a time and keeps a generated test only if it passes four
automatic filters and a review against the specification ({{llm_accepted}} tests).
With {{review_cases}} follow-up tests from an independent second review they raise the
mutation score of the six modules from {{t_score_baseline}} to {{t_score_both}}
({{t_adjusted}} without equivalent mutants) and kill {{t_killed_both}} of the
{{t_non_equivalent}} non-equivalent survivors. The LLM track killed more mutants with far
fewer tests and judged {{llm_equiv_confirmed}} of {{llm_equiv_claims}} claimed-equivalent
mutants correctly. The specification track found all {{findings}} places where the
library contradicts its documentation or the standards, among them a security filter
that any IPv6 address passes; {{findings_known_upstream}} of them were already known
upstream. Three sit in `card`, the module with the best mutation score (98.8%): they are
checks the code does not have, and no mutant can stand for code that was never written.
An independent second review by two AI agent sessions disagreed with 20 of 188 recorded
decisions; all were corrected.

</div>

[[block:keybox]]

## Contents {.nonum .notoc}

[[contents]]

## Introduction

### Motivation

The coverage and mutation labs of this course showed that a test suite can execute every
branch of a program and still miss faults, because executing code is not the same as
checking its results. Mutation testing measures the second part: it plants small faults
(mutants) and counts how many of them make a test fail. A mutant that survives points at
a line whose behaviour no test pins down.

Large language models can write unit tests in seconds, but a generated test that passes
is not necessarily a useful one. Industrial work at Meta (TestGen-LLM [1], ACH [2]) deals
with this by keeping a generated test only if it survives a chain of filters: it must
build, pass reliably, and add coverage or kill a mutant. We wanted to see how far this
idea carries on a real open-source library at course-project scale, and how the result
compares with the classical way of designing tests from a specification, which is what
this course teaches.

### Target project

`validators` [3] is an MIT-licensed Python library (about 1,100 GitHub stars, more than
fifty pull requests merged since July 2026) that decides whether a string is a valid
e-mail address, URL, domain name, IP address, card number, IBAN and so on. It suits the
project for three reasons. Every function maps a string to valid or invalid, so
partitions and boundaries are easy to state. The expected behaviour is written down
outside the code, in RFCs and ISO standards, which gives an independent oracle. And the
project runs its tests in CI but measures neither coverage nor mutation score, so a
measurement is news to its maintainers.

The library also needs better tests. Applications rely on its verdicts at login, before a
server fetches a URL, and in payment forms (Table 2 lists the impact per module). In the six
modules we chose, the upstream suite does not notice {{t_survivors}} of {{t_mutants}} planted
faults.

### Goals and questions

The proposal set three goals: (G1) in four to six modules reach at least 95% branch
coverage and kill at least half of the non-equivalent mutants that survive the existing
suite; (G2) contribute upstream; (G3) compare LLM-generated tests with tests designed by
equivalence partitioning and boundary value analysis. We turned G3 into three questions:

- **RQ1** How much does each track improve branch coverage and mutation score?
- **RQ2** What does each track find that the other does not?
- **RQ3** What is needed to make LLM-generated tests trustworthy, and how reliable is the
  model's own judgement that a mutant is equivalent?

[[block:goals]]

## Approach

[[block:pipeline]]

### Baseline measurement

**Test suite.** The baseline is the command upstream runs in CI, `pytest .`: 1,516
tests and 58 doctests, 1,574 in total. The library is a git submodule pinned at commit
`22786cc`, so every number in this report can be reproduced.

**Coverage.** coverage.py 7.17 in branch mode, per module.

**Mutation testing.** We use mutmut 2.5.1, as the proposal announced. `mutmut run` checks
one mutant at a time and rewrites the source file in place; on our machine that takes
about three seconds per mutant, more than two hours for the whole library. We therefore
ask the mutmut engine for the mutants through its Python interface and run them with a
small parallel runner (`pipeline/pool.py`, about 200 lines): each worker owns a private copy of
the library, writes one mutant into it, runs the upstream command with `-x`, and restores
the file. A mutant is *killed* if a test fails, if the module no longer imports, or if
the run exceeds 90 seconds; it *survives* if all 1,574 tests pass. The whole library
({{lib_mutants}} mutants) takes about 19 minutes on 18 workers.

Two safeguards keep the runner honest. Before any measurement it proves that a worker
really imports its own copy: a deliberately broken module must fail and the clean copy
must pass. And `pipeline/crosscheck.py` runs the unmodified `mutmut run` on all six
target modules (423 mutants) and compares the two verdicts mutant by mutant,
identifying a mutant by the line it changes and the text before and after the change.
All 423 agree; the pairs are listed in `results/crosscheck.json`.

### Specification track

For each target module the tests were designed from the function docstrings and the
standards they cite, following the Test Strategy Document (Section 3): an input model
with equivalence classes, three-value boundary analysis for every ordered limit, a
decision table where flags interact, and Hypothesis property tests where an independent
oracle exists. The design was made without access to mutation results: each module was
handled by a separate AI agent session that was not allowed to open `results/` (see
Section 6.3 for how AI tools were used). When the library disagreed with the
specification, the test asserts the specified behaviour and is marked
`xfail(strict=True)`; it becomes a *finding*.

### LLM track

**Generation.** For every mutant that survives the upstream suite, one prompt is built
from a fixed template (`llm/prompt_template.md`): the source of the module, the diff of
the mutant, the module's upstream test file, and the task "write one pytest test that
passes on the original code and fails on the mutant". The prompt asks for documented,
intended behaviour and offers two other answers: `EQUIVALENT:` if no input can tell the
versions apart, and `NO_SPEC_TEST:` if they differ only in undocumented behaviour. The
model was Claude Opus 5.5. No API key was available, so the {{llm_prompts}} prompts were
answered by Claude Code sub-agents on that model, in batches, each restricted to reading
its prompt files and writing its answer files: no code execution, no other files. Every
prompt and raw answer is in `llm/runs/opus-5-5/`; the scripts also contain an SDK
backend for anyone who has a key.

**Filters.** A generated test must pass four automatic checks
(`pipeline/llm_filter.py`):

- **F0 well-formed** – valid Python, exactly one test function with the requested name,
  no private names, mocks, network or randomness;
- **F1 passes** on the original code;
- **F2 stable** – passes ten runs in a row;
- **F3 useful** – kills at least one of the 119 survivors, or covers a branch the upstream
  suite does not cover.

**Repair.** A test that fails a filter is sent back once, together with the filter's
verdict (for example the assertion error, or "passes on the original *and* on the
mutant").

**Review.** Every test that passes the filters is checked against the specification and
either accepted unchanged or rejected with a reason: R1 contradicts the standard, R2
duplicate of an accepted test, R4 asserts something the standards leave open. Every
`EQUIVALENT` and `NO_SPEC_TEST` claim is checked too, by reading the code and, where an
input might tell the versions apart, by running it on both (`pipeline/probe.py`). All
decisions are recorded with their reason in `llm/review_decisions.py`.

The first pass of this review was made by the AI assistant that had built the pipeline. A
reviewer who built the thing under review is a weak check, so a second pass was made by
two fresh AI agent sessions that were given the repository but not the reasoning behind
it, and were asked to re-derive every decision from the standards and from their own runs
(Section 4.8).

### Evaluation

A mutant that survived the upstream suite can only be killed by the tests we added, so
each of the 119 survivors is run once against our tests with a JUnit report. The result
is a *kill matrix* (`results/killmatrix.json`): which test kills which mutant. From it
come the scores for the upstream suite alone, with the specification track, with the LLM
track and with both, the number of survivors each test kills, and the overlap between
the tracks. Survivors that nobody kills are triaged (Section 4.5), and we report the raw
mutation score and the score without the mutants shown to be equivalent. A third, small
set of tests (`tests/review/`) was added after the second review. It belongs to neither
track and is reported separately wherever the tracks are compared.

**Reproducibility.** Nothing in this report depends on the machine it was first measured
on. The whole chain was run again from a fresh clone of the repository in a fresh virtual
environment: all {{lib_mutants}} baseline verdicts, the cross-check against `mutmut run`,
the kill matrix, the coverage figures and the reproductions of all findings came out
identical. Independently, CI repeats the kill matrix on Linux on every push to `main` and
fails if a survivor that is recorded as killed is not killed any more.

## Test Strategy Document

This section is the test strategy the specification track followed. It was written
before the tests; the detailed design of each module (input model, every equivalence
class and boundary, decision tables, properties) is in Appendix D and, in the
repository, in `docs/strategy/`.

[[block:strategy_general]]

## Results

### Baseline: the upstream suite

The upstream suite covers {{cov_stmt_baseline}} of the statements and
{{cov_branch_baseline}} of the branches ({{cov_branches_baseline}}) of the library. Of
the {{lib_mutants}} mutants mutmut generates, it kills {{lib_killed}} ({{lib_score}}).
That figure is dominated by one module: `country` consists of lookup tables, mutmut
changes each of their 1,482 string entries, and the tests only spot-check a few. Without
`country` the score is {{lib_score_no_country}}. Appendix A lists all 29 modules.

<div class="twocol" markdown="1">
<div markdown="1">

[[block:covmut_fig]]

</div>
<div markdown="1">

Figure 2 repeats the lesson of the labs on real code. `hostname` has every branch
covered, yet 14 of its 52 mutants survive ({{hostname_score_baseline}}); `url` and
`email` cover 85% and 63% of their branches and score {{url_score_baseline}} and
{{email_score_baseline}}. `card` is the opposite case: one of its two branches is
uncovered, but only one of 81 mutants survives.

</div>
</div>

The six target modules contain {{t_mutants}} mutants, of which {{t_survivors}} survive
the upstream suite (mutation score {{t_score_baseline}}). These 119 survivors are the
yardstick for everything that follows.

### Coverage and mutation score (RQ1)

[[block:coverage]]

`email`, `hostname`, `ip_address` and `card` reach 100% branch coverage with the two
tracks. In `domain` ({{domain_branches_tracks}} with the two tracks) the two missing
branches belong to the `PYVLD_CACHE_TLD` cache switch, an environment variable that
appears nowhere in the documentation; a follow-up test of the second review sets the
variable and reaches them ({{domain_branches_both}}). In `url` ({{url_branches_both}}) the
two missing branches sit in an `except TypeError` fallback that cannot run when
`strict_query` is a `bool`, as documented. We take goal G1a as met with this one
documented exception.

[[block:scores_fig]]

[[block:mutation]]

The two tracks together kill {{t_killed_tracks}} of the 119 survivors, and the follow-up
tests of the second review (Section 4.8) kill {{t_review_only}} more. With all our tests
the mutation score of the six modules rises from {{t_score_baseline}} to
{{t_score_both}}. Of the {{t_remaining}} survivors that are left, {{t_equivalent}} are
equivalent on every supported Python version (Section 4.5); without them the score is
{{t_adjusted}}, and the share of the other survivors that is killed is
{{t_share_killed}}, against a goal of 50%. If the {{t_equivalent_here}} mutants that are
equivalent on the interpreter we used are left out as well, the figures are
{{t_adjusted_here}} and {{t_share_killed_here}}. Of the kills, {{xfail_flip_kills}} rest
on a strict-xfail test that unexpectedly passes (Section 4.3); counting only tests that
pass on the original code, {{t_killed_passing}} survivors are killed and the score is
{{t_score_passing}}.

### Specification track vs. LLM track (RQ2)

**The LLM track is the better mutant killer.** It kills {{t_killed_llm}} survivors with
{{llm_accepted}} tests; the specification track kills {{t_killed_spec}} with
{{spec_cases}} test cases. {{t_shared}} survivors are killed by both, {{t_llm_only}} only
by the LLM track and {{t_spec_only}} only by the specification track. That is what one
would expect: the LLM track is aimed at the survivors, one test per mutant, while most
specification-based cases check behaviour that the upstream suite already pins down in
some other way.

[[block:compare]]

[[block:fate_fig]]

What the LLM kills and the specification track does not is instructive. The
{{t_llm_only}} mutants fall into three groups. Nine change a default or an operator
whose effect only shows in a combination nobody thinks of from the grammar: the default
of `rfc_1034`, `cidr=False` passed on inside `hostname` (so that `192.168.0.0/24` is not
a host name), `&=` turned into `=` (so that a valid query hides an invalid path). Five
sit in the `url` code that strips the brackets of an IPv6 literal; killing them needs one
particular combination (user info, a bracketed address, no port) that no partition of
ours singled out. The remaining two can only be told apart by an input with a capital
`X` in the right place, because mutmut marks a changed string with `XX`; a test for
them is aimed at the tool more than at a plausible fault. A tester who works from RFC 3986
partitions the URL into scheme, authority, path and so on and has no reason to write
"the default of `rfc_1034` is off" as a test case. The mutant diff tells the model
exactly that.

Of the {{t_spec_only}} mutants that only the specification track kills,
{{xfail_flip_kills}} are a curiosity. None of them is killed by a passing test: each one
happens to *remove* a defect that a strict-xfail test documents (for example, raising the
length limit from 253 to 254 repairs finding F-06), so that test unexpectedly passes and
the run fails. In total {{spec_kills_xfail_only}} of the specification track's
{{t_killed_spec}} kills are of this kind; {{spec_kills_passing_tests}} survivors are
killed by ordinary passing tests. The other two, `email:78.0` and `domain:116.4`, were
also killed by a generated test until the second review rejected those tests for what
else they assert (Section 4.4).

<div class="label">Example: surviving mutant hostname:62.0 and the test the model wrote for it (accepted, verbatim)</div>

```diff
@@ -59,7 +59,7 @@
     maybe_simple: bool = True,
     consider_tld: bool = False,
     private: Optional[bool] = None,  # only for ip-addresses
-    rfc_1034: bool = False,
+    rfc_1034: bool = True,
     rfc_2782: bool = False,
 ):
     """Return whether or not given value is a valid hostname.
```

```python
def test_kill_hostname_62_0():
    """A trailing dot is rejected by default; it is only allowed when rfc_1034=True."""
    assert isinstance(hostname("example.com."), ValidationError)
    assert isinstance(hostname("this-pc."), ValidationError)
```

**The specification track is the only one that finds defects.** All {{findings}}
findings of Section 4.6 come from it. This is not an accident of this run but a property
of the method: a test that has to pass on today's code (filter F1) cannot report that
today's code is wrong. The specification track asks what the code *should* do, the LLM
track what it *does*.

One generated test shows the boundary between the two. For mutant `email:70.1` the model
wrote `assert isinstance(email("user@[192.168.0.1X]", ipv4_address=True), ValidationError)`,
a perfectly reasonable expectation. The test failed on the original code, because the
library accepts that address (finding F-07), and filter F1 threw it away. The pipeline
treats "fails on the original" as "the test is wrong"; here the test was right and the
code was wrong. In the repair round the model, told that its test fails, switched to a
different input that passes. (The second review later rejected that test as well: its
other assertion relies on an IPv6 address literal without the `IPv6:` tag.)

### Inside the LLM pipeline (RQ3)

[[block:funnel_fig]]

**Generation.** Figure 5 shows the totals; Appendix C has them per module. Of the {{llm_prompts}} answers, {{llm_tests_a1}} contained a test,
{{llm_equiv_a1}} claimed the mutant is equivalent and {{llm_nospec_a1}} that no test
can be written from the specification. All {{llm_tests_a1}} tests were well-formed
(F0), {{llm_f1_a1}} passed on the original code (F1), none was flaky (F2), and
{{llm_f3_a1}} killed at least one survivor (F3); {{llm_own_target_a1}} of those killed
the mutant they were written for. The single F1 failure is the one described
above. Seven of the {{llm_f3_fail_a1}} tests that killed nothing were written for two
lines of `url` that handle a bracketed IPv6 host after user info: the inputs either took
another path (a port after the bracket) or were rejected earlier by Python's own
`urlsplit`, which the model had not taken into account. The eighth asserted that a
254-character domain is invalid, which is true of the original and of the mutant.

**Repair.** The {{llm_repair_prompts}} failed candidates were sent back once with the
filter's verdict. {{llm_repair_kept}} came back as tests that pass all filters; for the
other five the model changed its answer to `EQUIVALENT` ({{llm_repair_equiv}}) or
`NO_SPEC_TEST` ({{llm_repair_nospec}}). All five claims were confirmed in review, the
four `EQUIVALENT` ones with a restriction to current CPython releases (Section 4.5). Feedback
from running the test is thus useful in both directions: it repairs tests, and it stops
the model from insisting on a test that cannot exist.

**Review of the tests.** Of the {{llm_kept}} tests that passed the filters,
{{llm_accepted}} were accepted and {{llm_rejected}} rejected:

- **{{llm_r2}} duplicates (R2).** Different mutants on the same line often get the same
  test: `email("user@[192.168.0.1]", ipv4_address=True)` was written four times. A
  duplicate kills nothing new and only adds maintenance cost.
- **{{llm_r1}} contradict the standard (R1).** Two assert that raw non-ASCII characters in
  the user name or password of a URL are valid (`http://user:pässwort@example.com/`);
  the library accepts them, RFC 3986 §3.2.1 requires percent-encoding. Two assert that
  `user@[2001:db8::1]` is a valid address; the library accepts it, RFC 5321 §4.1.3
  requires the tag `IPv6:` in front of the address (finding F-04). Kept, these tests
  would have frozen a leniency into the test suite.
- **{{llm_r4}} assert an open question (R4).** `domain("example.1X")` is asserted valid,
  but RFC 1123 and RFC 3696 disagree on whether a top-level label may start with a digit.
  `domain("EXÄMPLE.COM")` is asserted valid, which holds under IDNA 2003 and not under
  IDNA 2008. And the single label `com` is asserted to be no domain, although RFC 1034
  allows a name of one label.

Without the review, {{llm_rejected}} of {{llm_kept}} filtered tests ({{llm_rejected_pct}})
would have been merged although they are redundant or wrong. The filters check that a
test is *executable and useful against mutants*; only a reader who knows the
specification can check that it is *right*.

The two reviews did not find the same things. The first, by the assistant that had built
the pipeline, rejected {{llm_rejected_first_review}} tests. The second, independent one
rejected {{llm_second_review_tests}} more, the two IPv6 literals and two of the three
open questions above. In all four the first reviewer had accepted an assertion because
the library behaves that way, which is exactly what the review is there to catch.

**Review of the equivalence claims.** The model answered {{llm_equiv_claims}} mutants
with `EQUIVALENT`. {{llm_equiv_confirmed}} claims hold, with reasons such as "the value
contains exactly one `@` at this point, so splitting at most once or at most twice gives
the same parts"; four of them hold only on current CPython releases (Section 4.5).
{{llm_equiv_refuted}} claims are wrong, and all ten are the same mistake. mutmut changed
entries of a set of popular top-level domains in `domain`, for example `"COM"` to
`"XXCOMXX"`. The model argued that `COM` is still found in the full IANA list, so
nothing changes. It overlooked the other direction: the mutant now *accepts* the made-up
domain `example.xxcomxx`. We found this by running the expression on both versions:

```text
$ python -m pipeline.probe domain:20.0 "domain('example.xxcomxx', consider_tld=True)"
  original: ValidationError(func=domain, args={'value': 'example.xxcomxx', 'consider_tld': True})
  mutant:   True
  -> DIFFERENT
```

An equivalence claim from a language model therefore needs the same scepticism as a
generated test. Here 77% were right, which saves real triage work, but the wrong ones
were stated with the same confidence as the right ones.

The same goes for the {{llm_nospec_claims}} `NO_SPEC_TEST` answers, of which
{{llm_nospec_refuted}} were refuted in the second review. For two mutants in the bracket
handling of `hostname` the model, and the first reviewer with it, saw only inputs that
the original wrongly accepts. The reviewer found the other direction:
`hostname('[X::1]:80')` is rejected by the original, as RFC 3986 requires, and accepted
by the mutant.

### The survivors that remain

[[block:triage]]

The equivalent ones are, for example, a removed `@lru_cache` (performance only) or `rsplit(x, 2)`
where the text contains `x` exactly once. The second review compared the original and the
mutant on generated inputs and found no difference. Four more are equivalent only on current
CPython releases. The library supports older ones too, so we do not count these four as
equivalent in the adjusted score. Appendix C has the evidence for both groups. We chose not to
write tests for the ten *marker-only* mutants, because they would test an artefact of the tool.

### Defects found

The specification track produced {{findings_raw}} raw findings; merged by root cause
they are {{findings}}: {{findings_defects}} defects and {{findings_deviations}} deviations
(places where the library is stricter or looser than the standard and there is evidence
of a choice: an upstream test pins the behaviour, a maintainer has confirmed it, or the
code delegates on purpose). Every one is reproduced by `python -m pipeline.findings`,
which executes the expressions of the register against the pinned commit. Appendix B lists
all {{findings}} with their shortest reproduction, the standard they contradict and their severity.

Not all of them are new. When the second review searched the upstream tracker,
{{findings_known_upstream}} of the {{findings}} findings were already the subject of an
issue or pull request there. For those, this project
confirms a known problem and adds tests that pin it down; it did not discover it. For
the other {{findings_new_upstream}} we found no open upstream item. Four findings deserve
a closer look.

**F-09: `private=False` lets every IPv6 address through.** The docstrings of `hostname`
and `url` say about the `private` flag: "Embedded IP address is public if `False`,
private/local if `True`". A server-side application can use `url(u, private=False)` to
refuse URLs that point into its own network, a common guard against server-side request
forgery. For IPv4 this works. For IPv6 the flag is never looked at, because it is only
passed to `ipv4()`:

```text
url("http://127.0.0.1/", private=False)            ValidationError   (correct)
url("http://[::1]/", private=False)                True              (loopback)
url("http://[::ffff:127.0.0.1]/", private=False)   True              (IPv4-mapped loopback)
url("http://[fd00::1]/", private=False)            True              (unique local address)
```

It was found by the decision table of `hostname` (rule HN-DT-17: kind of host IPv6 ×
`private`). The gap was not unknown upstream: three pull requests of April 2026, #451 to
\#453, proposed a `private` parameter for `ipv6()` and were closed in October with a
request for a single reworked one. What our report adds is the consequence for
`hostname()` and `url()`, whose documentation promises the filter for every embedded
address. Because it weakens a security filter we raised it through the channel named in
the project's security policy (GitHub Discussions, category Security, #591) instead of
the ordinary issue tracker.

**F-10 to F-12: three missing checks in `card`.** `card_number` accepts fullwidth and
Arabic-Indic digits (`int("４")` is 4 in Python), a single `"0"`, and numbers longer
than the 19 digits ISO/IEC 7812 allows. `card` is our control module: with 80 of 81
mutants killed it has the best mutation score of the six, and it is where we found the
most clear-cut defects. The explanation is that all three are *faults of omission*. The
code that would check the character set and the length does not exist, so there is
nothing for a mutation tool to mutate and nothing for a mutant-guided LLM to be pointed
at. Mutation score measures how well the tests check the code that is there; it says
nothing about code that should be there. (The digits, F-10, had been reported upstream
ten days before our run, as issue #567; for the two length checks we opened a pull
request, see Section 4.7.)

**F-08: a 63-character host name is rejected.** The regular expression for single-label
host names allows 61 characters, and the comment next to it says so. RFC 1035 allows 63.
This is the classic off-by-N at a boundary, found by the boundary value `HN-BV` rows for
label lengths 61 / 62 / 63 / 64; it surfaces in `hostname`, `email` and `url`. An
upstream pull request for it (#544) has been open since October.

**F-01 and F-05** (quoted pairs in e-mail local parts; repeated brackets around address
literals) were found in an earlier exploratory run of this project on 21 November and
reported upstream then; this run found them again independently. Both were already
known upstream when we reported them (next section).

### Upstream contributions

#### Contribution log

Everything was sent to `python-validators/validators` from the group leader's account. The
states are those of 27 December 2026.

| Sent | Item | Finding | State |
|---|---|---|---|
| 21 Nov | issue #582, PR #585: quoted pairs in e-mail local parts | F-01 | closed by us; repeats issue #580 and PR #581, opened 19 minutes earlier |
| 21 Nov | issue #583, PR #586: repeated brackets around address literals | F-05 (e-mail part) | closed by us; repeats PR #535 of 22 October |
| 21 Nov | issue #584, PR #587: scheme of a URI compared case-sensitively | in `uri`, outside the six modules | closed by us; repeats PR #538 of 22 October |
| 24 Nov | Security discussion #591: `private` ignored for IPv6 hosts | F-09 | open |
| 24 Nov | PR #592: apply `private` to IPv6 hosts in `hostname()` and `url()`; 49 new test cases | F-09 | open, reviewed on 27 November |
| 24 Nov | PR #593: reject IDN labels that start or end with a hyphen; 19 new test cases | F-13 | open, reviewed on 13 December |
| 24 Nov | PR #594: reject card numbers of fewer than 8 or more than 19 digits; 9 new test cases | F-11, F-12 | open, reviewed on 29 November |

The first three pairs were a mistake. We sent them without searching the tracker, and each
repeats an item that was already open. Two of the pull requests are also wrong in a detail.
PR #585 changes the same pattern in `url.py`, which would make `url()` accept a backslash and
a double quote in the user name, against RFC 3986. PR #586 would newly accept
`user@[2001:db8::1%]]`. The second review found this. On 24 November we confirmed both faults
by running upstream `master`, our branches and the older pull requests side by side, and
closed the three pairs.

For #592 to #594 we searched the tracker first and put one problem in each pull request. Each
branch passes upstream's tool chain (pytest, Ruff, Pyright, Bandit) and its full suite on Python
3.11 to 3.14. When we opened them, each merged without conflict with every open upstream pull
request that touches the same files. These are our own runs. Upstream's CI does not start for a pull request from
a fork until a maintainer approves it, and no maintainer has. Every pull request states that
an AI assistant was used.

#### Interaction with maintainers and reviewers

- **Closing the duplicates, 24 November.** We closed each pair with a comment that points to
  the older item and names the fault in ours. The texts and links are in
  `docs/upstream/corrections.md`.
- **F-09, 24 November.** We raised it in GitHub Discussions, category Security, because that
  is the channel in the project's security policy. In October a maintainer had closed PRs #451
  to #453 and asked for a single reworked pull request. PR #592 is written to that request.
- **Review of #592, 27 November.** A contributor ran the branch, agreed with the approach and
  suggested tests that pin the documentation addresses `2001:db8::/32` as public, as
  `192.0.2.0/24` already is for IPv4. We added them and answered on 4 December.
- **Review of #594, 29 November.** The same contributor confirmed the limits and asked for
  nothing. They noted that the 2017 edition of the standard would allow a minimum of 10 digits.
  We answered on 4 December why we kept 8.
- **Review of #593, 13 December.** Another contributor confirmed the fix and showed what it
  leaves open: <code class="nb">-bücher.de</code> is now rejected, but the same name in its encoded form is still
  accepted. They suggested decoding <code class="nb">xn--</code> labels before the check and would not hold the pull
  request for it. The encoded string in the review does not decode to <code class="nb">-bücher</code>, but the point
  is right: on our branch the correct encoding, <code class="nb">xn---bcher-4ya.de</code>, is accepted. We have not
  changed the pull request or answered yet.

No maintainer has replied to any of our items so far.

#### Impact

None of the three open pull requests is merged, so goal G2 ("at least one merged") is not met.
Our tests have not caught a regression in upstream either: its `master` branch still stands at
the commit we pinned. Two results show that they can detect a change. They kill
{{t_killed_both}} faults that the upstream suite misses. And when the patch of #592, #593 or
\#594 is applied to the library, exactly the strict-xfail tests of its finding start to pass (6,
4 and 5 cases), and nothing else changes. What the project adds for upstream today is
{{findings}} reproducible findings, {{findings_new_upstream}} of them new to its tracker, and
three fixes that wait for a maintainer.

### Independent second review

The review decisions of Sections 4.4 to 4.6 were first made by the AI assistant that
also built the pipeline and drafted the tests. To check them, two fresh AI agent sessions
(Claude Fable 5.2) were started without the project's conversation history. One was
given the measurement and the surviving mutants, the other the findings, the upstream
reports and the generated tests. Both were told to assume that there are mistakes, to
decide each item themselves from the text of the standards and from commands they ran,
and only then to compare with the recorded decision. Their reports are in `docs/review/`.

The measurements held. The kill matrix reproduced byte for byte, a runner that the
reviewer wrote from scratch gave the recorded verdict for all 423 mutants of the six
modules, and none of ten ways in which our runner could give a wrong verdict turned out
to be real. The judgements held less well: in 20 of 188 items the reviewers disagreed
with the recorded decision, and in three more they were unsure. All 23 were followed up; Appendix C lists them. Three had
consequences for the results:

- Four accepted LLM tests, and the specification track in eight places, asserted verdicts that
  the standards do not support. The tests were rejected and the assertions corrected.
- Four survivors that had been written off can be told apart by inputs that conform to the
  standard. We added {{review_cases}} follow-up tests in `tests/review/`, which kill
  {{t_review_only}} survivors that neither track kills.
- Four equivalence verdicts hold only on current CPython releases (Section 4.5).

The second review is the work of a language model too, of the same family as the first,
and it is a second opinion, not a sign-off by a person. What it shows is how much a
review by the author of the work lets through: every one of the 20 disagreements was a
decision the first reviewer had recorded with a reason and with confidence.

## Discussion

### What we learned

**Coverage, mutation score and specification-based testing answer three different
questions.** Branch coverage asks whether code was executed, mutation score whether its
results were checked, and specification-based testing whether the code does what it is
supposed to do. `hostname` (100% branches, 73% mutation score) shows the gap between the
first two; `card` (99% mutation score, three defects) shows the gap between the last
two.

**The two tracks complement each other, in a fixed order.** Specification first: it
finds the defects, and its findings decide which generated tests are acceptable (the R1
rejections rest on it). Mutation-guided generation second: it closes the gaps a
specification does not describe (defaults, guards, configuration lists) at a cost of a
few seconds per test.

**An LLM in this role needs a reviewer who knows the specification.** The filters made
the output reliable in the narrow sense, since every kept test runs, is stable and kills
a mutant. They cannot make it correct. One in four filtered tests was redundant or
asserted behaviour that the standard forbids or leaves open, and one in four equivalence
claims was wrong. Reviewing 70 three-line tests and 49 one-paragraph claims is
nevertheless much less work than writing them.

**A review needs a reviewer who did not do the work.** The first review of the generated
tests was made by the same assistant that built the pipeline, and it let four tests pass
that assert what the library does instead of what the standard says. A second reviewer
that started from the standards found them, along with four survivors that had been
written off and eight findings that upstream already knew (Section 4.8). An independent
pass costs a fraction of the original work and changed about one decision in nine.

**Search before you report.** The first three pull requests we sent upstream repeat items
that were already open. The next three, sent after a search, do not (Section 4.7). The
search takes minutes and belongs before the report.

**"Fails on the original code" is not the same as "wrong test".** The one test the
filter F1 discarded pointed at a real defect. A pipeline that wants to find bugs, not
only to raise a score, should hand such tests to a human instead of deleting them.

### Threats to validity

- **One model, one run.** The LLM numbers come from a single run of one model at its
  default settings; another model or run will give different counts.
- **AI on both sides.** The specification-based tests were also drafted with an AI
  assistant (Section 6.3), so this is a comparison of two *methods* (specification-driven
  against mutant-driven), not of human against machine effort.
- **The answering set-up.** Without an API key the prompts were answered by sub-agents in
  batches of 7 to 14 prompts of the same module. Answers within a batch are therefore not
  strictly independent, and tokens and latency per call could not be recorded.
- **Reviewer judgement.** Accept/reject decisions, equivalence verdicts and the class of
  each finding are judgements. All are recorded with a reason so that they can be
  checked. A first pass was made by the AI assistant that built the pipeline, a second by
  two independent AI agent sessions (Section 4.8); both are language models of the same
  family and may share blind spots. No team member has checked the decisions by hand.
- **Interpreter.** Four equivalence verdicts hold only from CPython 3.11.12, 3.12.9 and
  3.13.2 on; we measured this on eight releases (Section 4.5) and give the adjusted
  score both ways.
- **Card standard.** ISO/IEC 7812-1 is not freely available. The limits used for `card`
  (digits only, 8 or 10 to 19 digits) come from public summaries, not from the text.
- **Tool dependence.** mutmut 2.5.1 has few operators and marks strings with `XX`;
  another tool would produce other mutants (ten of our survivors are artefacts of the
  marker). Scores are comparable between our test sets, not with other tools.
- **Scope.** Six modules of one library, at one commit.

## Project management

### Repository, issues, pull requests, CI

All work is in one GitHub repository. The plan was entered first as 19 issues in
five milestones (baseline and tooling; test strategy and specification track; LLM
track; evaluation and upstream; report and presentation); each piece of work was done on
a branch and merged through a pull request that closes its issues. GitHub Actions runs
on every pull request and on `main`: lint with the upstream ruff rules, the upstream
suite on the pinned commit, our tests, branch coverage for the five test sets, and, on
`main`, the mutation re-check, which fails if a survivor that the committed result
records as killed is no longer killed. A dated progress log is kept in
`docs/progress.md`, and the commit history is in Appendix F.

### Division of work

The proposal assigned coordination and the LLM pipeline to 沈昱成, baseline, mutation
analysis and CI to 謝宜宸, and the Test Strategy Document, the specification-based tests
and upstream communication to 曾彥熹. The three of us worked on one computer and through
one GitHub account, the group leader's, so the commit history does not show who did what;
this section does.

- **Implementation, 21 to 24 November.** The pipeline, both tracks, the evaluation, the
  report and the slides were built in one concentrated effort directed by 沈昱成, with
  heavy use of an AI coding assistant.
- **Second review, 24 November.** Run by two independent AI agent sessions at the group
  leader's direction, one for each of the other members' areas (Section 4.8).
- **Final checks, 4 December.** 謝宜宸 and 曾彥熹 each directed an AI session for their own part.
  謝宜宸's re-ran the cross-check and the kill matrix in a fresh clone, both identical to the
  recorded files, and checked twelve of the unkilled survivors. 曾彥熹's re-checked the 21
  findings and 27 decisions of the LLM review against the standards (no disagreement), read 32
  design rows against their tests, fixed seven documentation problems, and wrote the tests that
  the review of #592 suggested. These are AI runs at a member's request, not checks made by
  hand. The reports are in `docs/review/`.
- **Presentation.** Each member presents the part of the talk that matches the
  proposal: 謝宜宸 the measurement, the results and the demo; 曾彥熹 the test strategy,
  the specification track, the comparison and the findings; 沈昱成 the introduction, the
  LLM track, the review and the outlook.

### AI process statement

**Tools used.** Claude Code with the models Claude Opus 5.5 and Claude Fable 5.2, in three
roles that should be kept apart.

- **As the subject of the experiment.** The LLM track is the experiment: Claude Opus 5.5
  wrote the tests and the equivalence claims, from saved prompts, and the raw answers are
  in the repository.
- **As an implementation assistant.** Claude Code (Claude Fable 5.2) wrote the measurement
  and LLM pipeline, the build scripts for this report and the slides, and drafts of the
  text, under the direction of the group leader. The specification-based tests and the
  per-module test designs were drafted by six separate Claude Code agent sessions, one
  per module, which worked from the docstrings and standards and were not given access
  to mutation results. The follow-up tests in `tests/review/` were written by Claude Code
  from inputs the second review found.
- **As reviewers.** The review of the generated tests, the equivalence verdicts and the
  classification of findings were first proposed by Claude Code, with a written reason
  for each decision, and then re-checked from scratch by two independent Claude Fable 5.2
  agent sessions (Section 4.8). Where the two passes disagreed the stricter reading was
  taken and the reason recorded. None of these decisions has been confirmed by hand by a
  team member.

**Two prompts that worked well.** The first is the generation prompt of the LLM track. These
are its first rule and two of its three answer formats, verbatim from `llm/prompt_template.md`:

```text
1. Assert documented, intended behaviour through the public API. Decide what the correct
   result is from the docstrings and the standards they cite, not from what the code
   happens to do. If the only inputs that tell the two versions apart rely on behaviour
   that is undocumented or contradicts the standard, say so instead of writing a test
   (see "Other answers" below).

- one line starting with `EQUIVALENT:` followed by a short justification, if no input can
  make the original and the mutant behave differently; or
- one line starting with `NO_SPEC_TEST:` followed by a short justification, if the
  two versions differ only on undocumented or non-standard behaviour.
```

It worked because the model may answer that no test exists. It did so for
{{llm_noanswer_a1}} of the {{llm_prompts}} mutants in the first round, and all
{{llm_tests_a1}} tests it did write were well-formed. The second is the repair prompt, which
repeats the first one and adds the previous answer and what happened to it. For mutant
`email:63.3` it ended:

```text
The test passes on the original code AND on the mutated code, so it does not detect the mutant email:63.3.

Answer again, in the same format, with a corrected test (or `EQUIVALENT:` /
`NO_SPEC_TEST:` if you now conclude that no such test exists).
```

The model then withdrew its test and gave the right reason: the only input that separates the
two versions is a 253-character name with a trailing root dot, which RFC 1034 permits.

**How we checked the output.** No answer was used because the model said so. Every generated
test had to pass on the original code, stay stable over ten runs and kill a mutant, and was
then read against the standard (Section 4.4). The checks caught real errors: {{llm_f3_fail_a1}} tests
detected no mutant, {{llm_equiv_refuted}} of
{{llm_equiv_claims}} equivalence claims were false, and review rejected {{llm_rejected}} tests
that had passed every automatic filter. One more test failed on the original code, and there
the test was right and the library wrong (Section 4.3). A second review by fresh agent sessions then disagreed
with 20 of 188 decisions of the first (Section 4.8). Every number in this report comes from
running the scripts in the repository.

## Conclusion and reflections

### Conclusion

On six modules of `validators`, specification-based tests and mutation-guided LLM tests
together with a few follow-up tests raise the mutation score from {{t_score_baseline}} to
{{t_score_both}} ({{t_adjusted}} without equivalent mutants) and kill {{t_share_killed}}
of the non-equivalent survivors. The LLM was the cheaper and more effective mutant
killer and a mostly reliable judge of equivalent mutants, but it found no defect, and a
quarter of its filtered tests and a quarter of its equivalence claims did not survive
review. The {{findings}} findings, including a bypass of the library's private-address
filter and three missing checks in its best-covered module, came from equivalence
classes, boundary values and decision tables derived from the standards;
{{findings_known_upstream}} of them were already known upstream. Mutation testing told
us where the existing code was unchecked, and only the specification could tell us where
the code itself was wrong or missing. An independent second review then told us where
our own judgement had been too generous: it changed 20 of 188 recorded decisions, and it
is the reason this report states what was already known upstream and what was not done
by hand.

### The hardest part

The hardest part was deciding what the correct answer is. A model writes a test in seconds and
the pipeline runs it against its mutant without help. Whether the expected value is *right* can
only be settled by reading the standard, and the standards leave gaps: RFC 1123 and RFC 3696
disagree on whether a top-level label may start with a digit, and an upper-case `EXÄMPLE.COM`
is valid under IDNA 2003 but not under IDNA 2008. The first review went wrong exactly here. It
accepted four tests because the library behaves that way, and the second review disagreed with
20 of its 188 decisions.

Working with a project that is not ours was the second difficulty. We sent three duplicate
reports before we learned to search first, and we cannot influence when a maintainer looks at
the fixes that are open now.

### With two more weeks

In this order:

1. **Finish the upstream work.** Answer the review of #593 and decide whether to decode `xn--`
   labels there, and make the changes maintainers ask for in #592 to #594. Then report the
   seven defects upstream does not know yet (F-02, F-06 and F-16 to F-20), one at a time and
   each with a fix and tests.
2. **Check a sample of the review decisions by hand.** Every decision in this project was made
   by language models. A sample confirmed by the three of us would show how far their verdicts
   agree with a person's.
3. **Repeat the LLM run.** Our numbers come from one run of one model. Several runs through the
   API, with more than one model, would show how much of the result is chance and what an
   accepted test costs. One variant would put the docstring and the RFC excerpt into the prompt,
   to see whether fewer tests assert what the library does instead of what the standard says.

After that we would change the pipeline itself: pass tests that fail on the original code to a
person as defect candidates (the one that filter F1 discarded pointed at F-07), check
equivalence claims automatically on generated inputs and several CPython releases, leave out
mutants that only the `XX` marker can tell apart, compare with a second mutation tool, and
extend the work to `uri`, the next module on the risk list.

## References {.nonum}

<div class="refs" markdown="1">

[1] N. Alshahwan, J. Chheda, A. Finogenova, et al., "Automated Unit Test Improvement using Large Language Models at Meta," in *Companion Proc. ACM Int. Conf. on the Foundations of Software Engineering (FSE)*, 2024.

[2] C. Foster, A. Gulati, M. Harman, et al., "Mutation-Guided LLM-based Test Generation at Meta," arXiv:2501.12862, 2025.

[3] python-validators/validators, https://github.com/python-validators/validators

[4] mutmut, a mutation testing system for Python, https://github.com/boxed/mutmut

[5] P. Ammann and J. Offutt, *Introduction to Software Testing*, 2nd ed. Cambridge University Press, 2016.

[6] RFC 1035, RFC 1123, RFC 3986, RFC 4291, RFC 5321, RFC 5322, https://www.rfc-editor.org; ISO/IEC 7812-1:2017, *Identification cards – Identification of issuers – Part 1: Numbering system*.

</div>

## Baseline of all modules {.appendix .newpage}

[[block:baseline_fig]]

[[block:baseline_all]]

## Findings {.appendix .newpage}

[[block:findings]]

## Details of the reviews {.appendix}

### Survivors that are equivalent on every supported Python version

{{t_equivalent}} survivors belong here: removal of `@lru_cache` (performance only), `rsplit(x, 2)`
where the text contains `x` exactly once, a character added to a regular-expression class that
already contains it, and a fallback branch that cannot run when its argument is a `bool`, as
documented. The second review did not take these
verdicts on trust. It compared the original and the mutant on generated inputs (1,100 to
6,000 per public function that reaches the mutated line) and, for the four mutants that
add a character to a regular-expression class, on every code point in the affected
positions (all of Unicode for the two in `url`, U+0000 to U+2FFF for the two in
`domain`), and found no difference.

### Survivors that are equivalent only on current CPython releases

{{t_equivalent_here}} survivors are equivalent only on current CPython releases. They sit
behind a check of bracketed hosts in Python's `urlsplit`. We ran each of them, with and
without the mutant, on eight real CPython releases (`python -m pipeline.versions`,
`results/url_bracket_versions.json`):

| CPython | url:109.0 | url:109.3 | url:125.0 | url:125.3 |
|---|---|---|---|---|
| 3.11.3 | differs | differs | differs | differs |
| 3.11.4, 3.12.8, 3.13.1 | same | differs | differs | differs |
| 3.11.15, 3.12.9, 3.13.2, 3.14.6 | same | same | same | same |

For example, `url('http://[::1]]/')` is rejected by the original everywhere, and accepted
by `url:109.3` on 3.13.1 but not on 3.13.2. The library's `requires-python >= 3.11`
admits all eight releases, so we list these four separately and do not treat them as
equivalent in the adjusted score. On the interpreter of the measurements (3.13.9) and in
CI no test can kill them.

### The LLM track per module

[[block:llm_table]]

### What the second review changed

[[block:second_review]]

- **Tests that assert too much.** Four accepted LLM tests assert verdicts that the
  standards do not support (Section 4.4). The specification track asserted the same in
  eight places: six cases now use the tagged literal and are expected failures of F-04,
  one assertion of a property test was removed, and one case uses lower case.
- **Survivors written off too early.** Four survivors filed under "outside the
  specification" can be told apart by inputs that conform to the standard, for example
  `hostname('[X::1]:80')`, which must be rejected, and `domain('123.XXX')`, which must be
  accepted. We added {{review_cases}} follow-up tests in `tests/review/`, which also cover
  the undocumented cache switch of `domain` and the two mutants that lost their LLM test.
  They kill {{t_review_only}} survivors that neither track kills. They were written after
  the fact and with the mutants in view, so they are counted separately and take no part
  in the comparison of the two tracks.
- **Equivalence that depends on the interpreter.** Four mutants are equivalent only on
  current CPython releases (Section 4.5).
- **Findings.** One finding listed a module it does not affect, one named the wrong
  cause, and two with the same origin had different classes (Section 4.6). The upstream
  reports had not been checked against the tracker at all (Section 4.7).
- **A claim stronger than its check.** The cross-check with `mutmut run` compared, per
  verdict, the list of changes, which fixes 131 of the 140 verdicts individually. It now
  compares mutant by mutant, on all six modules (423 mutants; Section 2.1).

### Two faults in the first cross-check

The first version
of the cross-check covered three modules. Extending it on 4 December exposed two faults
in the cross-check itself, not in the measurements: it counted mutmut's "suspicious"
verdict, which means a kill that took unusually long, as a survivor, and line-ending
differences at the end of `card.py` left five mutants without a partner.

## Detailed test design per module {.appendix .newpage}

The following pages are the design documents of the specification track, one per
module, as kept in `docs/strategy/`. Ids in the tables are the pytest ids of the test
cases. Rows marked "BUG-…" are the raw findings; Appendix B merges them by root cause.

[[block:strategy_modules]]

## Reproducing the results {.appendix .newpage}

```text
git clone --recurse-submodules <repository>
pip install -r requirements.txt

python -m pytest tests                      # our {{our_cases}} test cases
python -m pipeline.baseline                 # every mutant against the upstream suite (~20 min)
python -m pipeline.crosscheck               # compare with `mutmut run` on the six target modules
python -m pipeline.coverage_report          # branch coverage for the five test sets
python -m pipeline.llm_generate --run NAME  # build prompts; calls the model if a key is set
python -m pipeline.llm_filter --run NAME    # filters F0-F3 on the saved answers
python llm/review_decisions.py              # write llm/review.json from the recorded decisions
python -m pipeline.llm_assemble --run NAME  # accepted tests -> tests/llm/
python -m pipeline.killmatrix               # which test kills which survivor
python -m pipeline.evaluate                 # results/summary.json
python -m pipeline.findings                 # re-run every finding's reproduction
python -m pipeline.versions                 # four url mutants on eight CPython releases (uv)
python report/figures.py && python report/build_report.py
```

The scripts run on Windows and Linux; the report itself is printed with Microsoft Edge
or Chrome. A demonstration of one mutant going through the pipeline is
`python demo/demo.py`; `demo/demo.mp4` is a recording of a real run of it (about 53 seconds, with Chinese subtitles),
made by `demo/record_video.py`.

## Commit history {.appendix}

[[block:commits]]
