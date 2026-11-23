<div class="titleblock">
<div class="course">Software Testing 2026 · Final Project Report</div>
<div class="title">Mutation-Guided LLM Test Generation for the <code>validators</code> Python Library</div>
<div class="subtitle">Specification-based tests and LLM-generated tests on six modules of an open-source library</div>
<div class="meta">
<div class="k">Group</div><div>Group33 — 沈昱成 (leader), 謝宜宸, 曾彥熹</div>
<div class="k">Category</div><div>1 · Open Source Testing Contribution, with the AI-Assisted Software Testing theme</div>
<div class="k">Target</div><div>python-validators/validators, commit <code>22786cc</code> (release 0.36.0)</div>
<div class="k">Repository</div><div>github.com/yuchengshen931122-creator/st2026-final-group33 (private; access on request)</div>
</div>
</div>

<div class="abstract" markdown="1">

**Abstract.** We measured the test suite of `validators` with mutation testing
(mutmut, {{lib_mutants}} mutants) and added tests to six of its modules in two
independent ways. The **specification track** derives tests from the docstrings and
the RFCs with equivalence partitioning, boundary value analysis, decision tables and
property-based testing ({{spec_cases}} test cases). The **LLM track** gives a language
model one surviving mutant at a time and keeps a generated test only if it passes four
automatic filters and a review against the specification ({{llm_accepted}} tests).
Together they raise the mutation score of the six modules from {{t_score_baseline}} to
{{t_score_both}} ({{t_adjusted}} without the {{t_equivalent}} equivalent mutants) and kill
{{t_killed_both}} of the {{t_non_equivalent}} non-equivalent survivors. The two tracks
turned out to be good at different things. The LLM track killed more mutants with far
fewer tests, and judged {{llm_equiv_confirmed}} of {{llm_equiv_claims}} claimed-equivalent
mutants correctly. The specification track found all {{findings}} places where the
library contradicts its own documentation or the standards it cites, among them a
security filter that any IPv6 address passes. Three of the findings sit in `card`,
the module with the best mutation score of the six (98.8%): they are checks the code
does not have, and no mutant can stand for code that was never written.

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
must pass. And `pipeline/crosscheck.py` runs the unmodified `mutmut run` on three
modules (`email`, `hostname`, `ip_address`, 140 mutants) and compares the verdict of
every single mutant with ours; they are identical.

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

### Evaluation

A mutant that survived the upstream suite can only be killed by the tests we added, so
each of the 119 survivors is run once against our tests with a JUnit report. The result
is a *kill matrix* (`results/killmatrix.json`): which test kills which mutant. From it
come the scores for the upstream suite alone, with the specification track, with the LLM
track and with both, the number of survivors each test kills, and the overlap between
the tracks. Survivors that nobody kills are triaged by hand (Section 4.5), and we report
the raw mutation score and the score without the mutants shown to be equivalent.

## Test Strategy Document {.newpage}

This section is the test strategy the specification track followed. It was written
before the tests; the detailed design of each module (input model, every equivalence
class and boundary, decision tables, properties) is in Appendix B and, in the
repository, in `docs/strategy/`.

[[block:strategy_general]]

## Results {.newpage}

### Baseline: the upstream suite

The upstream suite covers {{cov_stmt_baseline}} of the statements and
{{cov_branch_baseline}} of the branches ({{cov_branches_baseline}}) of the library. Of
the {{lib_mutants}} mutants mutmut generates, it kills {{lib_killed}} ({{lib_score}}).
That figure is dominated by one module: `country` consists of lookup tables, mutmut
changes each of their 1,482 string entries, and the tests only spot-check a few. Without
`country` the score is {{lib_score_no_country}}.

[[block:baseline_fig]]

[[block:covmut_fig]]

Figure 3 repeats the lesson of the labs on real code. `hostname` has every branch
covered, yet 14 of its 52 mutants survive ({{hostname_score_baseline}}); `url` and
`email` cover 85% and 63% of their branches and score {{url_score_baseline}} and
{{email_score_baseline}}. `card` is the opposite case: one of its two branches is
uncovered, but only one of 81 mutants survives.

The six target modules contain {{t_mutants}} mutants, of which {{t_survivors}} survive
the upstream suite (mutation score {{t_score_baseline}}). These 119 survivors are the
yardstick for everything that follows.

### Coverage and mutation score (RQ1)

[[block:coverage]]

`email`, `hostname`, `ip_address` and `card` reach 100% branch coverage. The branches
that remain are not reachable through documented behaviour. In `url` (18 of 20) the two
missing branches sit in an `except TypeError` fallback for Python versions before 3.9.2,
which the project no longer supports. In `domain` (16 of 18) they belong to the
`PYVLD_CACHE_TLD` cache switch, an environment variable that appears nowhere in the
documentation. We take goal G1a as met with these two documented exceptions.

[[block:scores_fig]]

[[block:mutation]]

Both tracks together kill {{t_killed_both}} of the 119 survivors, which raises the
mutation score of the six modules from {{t_score_baseline}} to {{t_score_both}}. Of the
{{t_remaining}} survivors that are left, {{t_equivalent}} are equivalent (Section 4.5);
without them the score is {{t_adjusted}}, and the share of non-equivalent survivors
killed is {{t_share_killed}}, against a goal of 50%.

### Specification track vs. LLM track (RQ2)

[[block:compare]]

[[block:fate_fig]]

**The LLM track is the better mutant killer.** It kills {{t_killed_llm}} survivors with
{{llm_accepted}} tests; the specification track kills {{t_killed_spec}} with
{{spec_cases}} test cases. {{t_shared}} survivors are killed by both, {{t_llm_only}} only
by the LLM track and {{t_spec_only}} only by the specification track. That is what one
would expect: the LLM track is aimed at the survivors, one test per mutant, while most
specification-based cases check behaviour that the upstream suite already pins down in
some other way.

What the LLM kills and the specification track does not is instructive. The
{{t_llm_only}} mutants fall into three groups. Nine change a default or an operator
whose effect only shows in a combination nobody thinks of from the grammar: the default
of `rfc_1034`, `cidr=False` passed on inside `hostname` (so that `192.168.0.0/24` is not
a host name), `&=` turned into `=` (so that a valid query hides an invalid path). Five
sit in the `url` code that strips the brackets of an IPv6 literal; killing them needs one
particular combination (user info, a bracketed address, no port) that no partition of
ours singled out. The remaining four can only be told apart by an input with a capital
`X` in the right place, because mutmut marks a changed string with `XX`; a test for
them is aimed at the tool more than at a plausible fault. A tester who works from RFC 3986
partitions the URL into scheme, authority, path and so on and has no reason to write
"the default of `rfc_1034` is off" as a test case. The mutant diff tells the model
exactly that.

The {{t_spec_only}} mutants that only the specification track kills are a curiosity.
None is killed by a passing test: each one happens to *remove* a defect that a
strict-xfail test documents (for example, raising the length limit from 253 to 254
repairs finding F-06), so that test unexpectedly passes and the run fails. In total
{{spec_kills_xfail_only}} of the specification track's {{t_killed_spec}} kills are of this
kind; {{spec_kills_passing_tests}} survivors are killed by ordinary passing tests.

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
different input that passes.

### Inside the LLM pipeline (RQ3)

[[block:funnel_fig]]

[[block:llm_table]]

**Generation.** Of the {{llm_prompts}} answers, {{llm_tests_a1}} contained a test,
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
`NO_SPEC_TEST` ({{llm_repair_nospec}}), and all five claims held up in review. Feedback
from running the test is thus useful in both directions: it repairs tests, and it stops
the model from insisting on a test that cannot exist.

**Review of the tests.** Of the {{llm_kept}} tests that passed the filters,
{{llm_accepted}} were accepted and {{llm_rejected}} rejected:

- **{{llm_r2}} duplicates (R2).** Different mutants on the same line often get the same
  test: `email("user@[192.168.0.1]", ipv4_address=True)` was written four times. A
  duplicate kills nothing new and only adds maintenance cost.
- **{{llm_r1}} contradict the standard (R1).** Both assert that raw non-ASCII characters in
  the user name or password of a URL are valid (`http://user:pässwort@example.com/`).
  The library accepts them, RFC 3986 §3.2.1 requires percent-encoding. Kept, these tests
  would have frozen a leniency into the test suite.
- **{{llm_r4}} asserts an open question (R4).** `domain("example.1X")` is asserted valid;
  RFC 1123 and RFC 3696 disagree on whether a top-level label may start with a digit.

Without the review, {{llm_rejected}} of {{llm_kept}} filtered tests (19%) would have
been merged although they are redundant or wrong. The filters check that a test is
*executable and useful against mutants*; only a reader who knows the specification can
check that it is *right*.

**Review of the equivalence claims.** The model answered {{llm_equiv_claims}} mutants
with `EQUIVALENT`. {{llm_equiv_confirmed}} claims are correct, with reasons such as "this
branch only runs on Python older than 3.9.2" or "the value contains exactly one `@` at
this point, so splitting at most once or at most twice gives the same parts".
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

### The survivors that remain

[[block:triage]]

{{t_remaining}} of the 119 survivors are killed by neither track. {{t_equivalent}} are
equivalent: dead code for old Python versions, removal of `@lru_cache` (performance
only), `rsplit(x, 2)` where the text contains `x` exactly once, a character added to a
regular-expression class that already contains it. The ten *marker-only* mutants are the
refuted claims from the previous section; they are not equivalent, but the only input
that separates them contains mutmut's own `XX` marker, and we chose not to write tests
against an artefact of the tool. The remaining seven differ from the original only
outside the specification: behind the undocumented cache switch, in the wording of an
error text, on inputs where the original itself is wrong, or where the only test found
was rejected in review.

### Defects found

[[block:findings]]

The specification track produced {{findings_raw}} raw findings; merged by root cause
they are {{findings}}: {{findings_defects}} defects and {{findings_deviations}} deviations
(places where the library is deliberately or by inheritance stricter or looser than the
standard). Every one is reproduced by `python -m pipeline.findings`, which executes the
expressions of the register against the pinned commit. Four deserve a closer look.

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
`private`), a combination the flag's author evidently never tried. Because it weakens a
security filter we have not opened a public issue; it will be raised through the
channel named in the project's security policy.

**F-10 to F-12: three missing checks in `card`.** `card_number` accepts fullwidth and
Arabic-Indic digits (`int("４")` is 4 in Python), a single `"0"`, and numbers longer
than the 19 digits ISO/IEC 7812 allows. `card` is our control module: with 80 of 81
mutants killed it has the best mutation score of the six, and it is where we found the
most clear-cut defects. The explanation is that all three are *faults of omission*. The
code that would check the character set and the length does not exist, so there is
nothing for a mutation tool to mutate and nothing for a mutant-guided LLM to be pointed
at. Mutation score measures how well the tests check the code that is there; it says
nothing about code that should be there.

**F-08: a 63-character host name is rejected.** The regular expression for single-label
host names allows 61 characters, and the comment next to it says so. RFC 1035 allows 63.
This is the classic off-by-N at a boundary, found by the boundary value `HN-BV` rows for
label lengths 61 / 62 / 63 / 64; it surfaces in `hostname`, `email` and `url`.

**F-01 and F-05** (quoted pairs in e-mail local parts; repeated brackets around address
literals) were found in an earlier exploratory run of this project on 21 November and
reported upstream then; this run found them again independently.

### Upstream contributions

Three issues with fix pull requests are open in `python-validators/validators`, opened
on 21 November 2026 from the group leader's account:

| Finding | Issue | Pull request | Change |
|---|---|---|---|
| F-01 quoted pairs | #582 | #585 | restore the character class of the quoted pair in `email` and `url`; regression test |
| F-05 repeated brackets (e-mail part) | #583 | #586 | strip exactly one bracket pair; regression test |
| scheme of a URI compared case-sensitively (module `uri`, outside the six targets) | #584 | #587 | lower-case the scheme before dispatch; regression test |

Each pull request contains the fix and a regression test that fails before and passes
after it, passes the project's own checks (pytest, ruff, pyright), and states that an AI
assistant was used. None has been reviewed by a maintainer yet, so goal G2 ("at least
one merged") is not met at the time of writing. The other findings are documented with
reproductions in `docs/findings.md`; we will report them in small batches rather than
flood a volunteer project with eighteen issues at once.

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
a mutant. They cannot make it correct. One in five filtered tests was redundant or
asserted behaviour the standard forbids, and one in four equivalence claims was wrong.
Reviewing 70 three-line tests and 49 one-paragraph claims is nevertheless much less work
than writing them.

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
  checked, and a first pass was made by the AI assistant; the team's sign-off is tracked
  in the repository (issue #19).
- **Tool dependence.** mutmut 2.5.1 has few operators and marks strings with `XX`;
  another tool would produce other mutants (ten of our survivors are artefacts of the
  marker). Scores are comparable between our test sets, not with other tools.
- **Scope.** Six modules of one library, at one commit.

## Project management

### Repository, issues, pull requests, CI

All work is in one private GitHub repository. The plan was entered first as 19 issues in
five milestones (baseline and tooling; test strategy and specification track; LLM
track; evaluation and upstream; report and presentation); each piece of work was done on
a branch and merged through a pull request that closes its issues. GitHub Actions runs
on every pull request and on `main`: lint with the upstream ruff rules, the upstream
suite on the pinned commit, our tests, branch coverage for the four test sets, and, on
`main`, the mutation re-check, which fails if our tests kill fewer survivors than the
committed result.

[[block:commits]]

### Division of work

The proposal assigned coordination and the LLM pipeline to 沈昱成, baseline, mutation
analysis and CI to 謝宜宸, and the Test Strategy Document, the specification-based tests
and upstream communication to 曾彥熹. In the event the implementation was carried out in
one concentrated effort from the group leader's account with heavy use of an AI coding
assistant, which the commit history shows. The remaining work is review by people:
checking the review decisions, the findings and the equivalence verdicts by hand,
following the upstream pull requests, and preparing the presentation. It is assigned in
issue #19 and will be done through pull requests so that each member's contribution is
visible in the history.

### Use of AI tools

This project used AI tools extensively, in three roles that should be kept apart.

- **As the subject of the experiment.** The LLM track is the experiment: Claude Opus 5.5
  wrote the tests and the equivalence claims, from saved prompts, and the raw answers are
  in the repository.
- **As an implementation assistant.** Claude Code (Claude Fable 5.2) wrote the measurement
  and LLM pipeline, the build scripts for this report and the slides, and drafts of the
  text, under the direction of the group leader. The specification-based tests and the
  per-module test designs were drafted by six separate Claude Code agent sessions, one
  per module, which worked from the docstrings and standards and were not given access
  to mutation results.
- **As a first-pass reviewer.** The review of the generated tests, the equivalence
  verdicts and the classification of findings were proposed by Claude Code with a written
  reason for each decision. They are not yet independently confirmed by a team member.

Every number in this report is produced by running the scripts in the repository, not by
a model's statement about them.

## Conclusion

On six modules of `validators`, specification-based tests and mutation-guided LLM tests
together raise the mutation score from {{t_score_baseline}} to {{t_score_both}}
({{t_adjusted}} without equivalent mutants) and kill {{t_share_killed}} of the
non-equivalent survivors. The LLM was the cheaper and more effective mutant killer and a
mostly reliable judge of equivalent mutants, but it found no defect, and a fifth of its
filtered tests and a quarter of its equivalence claims did not survive review. The
{{findings}} findings, including a bypass of the library's private-address filter and
three missing checks in its best-covered module, came from equivalence classes, boundary
values and decision tables derived from the standards. Mutation testing told us where the
existing code was unchecked; only the specification could tell us where the code itself
was wrong or missing.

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

[[block:baseline_all]]

## Detailed test design per module {.appendix .newpage}

The following pages are the design documents of the specification track, one per
module, as kept in `docs/strategy/`. Ids in the tables are the pytest ids of the test
cases. Rows marked "BUG-…" are the raw findings; Section 4.6 merges them by root cause.

[[block:strategy_modules]]

## Reproducing the results {.appendix .newpage}

```text
git clone --recurse-submodules <repository>
pip install -r requirements.txt

python -m pytest tests                      # our 921 test cases
python -m pipeline.baseline                 # every mutant against the upstream suite (~20 min)
python -m pipeline.crosscheck               # compare with `mutmut run` on three modules
python -m pipeline.coverage_report          # branch coverage for the four test sets
python -m pipeline.llm_generate --run NAME  # build prompts; calls the model if a key is set
python -m pipeline.llm_filter --run NAME    # filters F0-F3 on the saved answers
python llm/review_decisions.py              # write llm/review.json from the recorded decisions
python -m pipeline.llm_assemble --run NAME  # accepted tests -> tests/llm/
python -m pipeline.killmatrix               # which test kills which survivor
python -m pipeline.evaluate                 # results/summary.json
python -m pipeline.findings                 # re-run every finding's reproduction
python report/figures.py && python report/build_report.py
```

The scripts run on Windows and Linux; the report itself is printed with Microsoft Edge
or Chrome. A two-minute demonstration of one mutant going through the pipeline is
`python demo/demo.py`.
