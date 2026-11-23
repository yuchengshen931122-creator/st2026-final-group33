# Independent review: measurement and surviving mutants

Reviewer: independent AI agent (Claude Fable 5.2), 2026-11-24. Scope: whether the kill
matrix and the baseline reproduce, whether the project's own mutation runner can give a
wrong verdict, the recorded reason for each of the 50 survivors that no test kills, and
the arithmetic of `results/summary.json`.

## Summary

68 items checked: **59 agree, 9 disagree, 0 could not decide.**

| Part | Items | Agree | Disagree |
|---|---|---|---|
| Task 1 – measurements reproduce | 3 | 2 | 1 |
| Task 2 – ways the runner could be wrong | 10 | 10 | 0 |
| Task 3 – the 50 unkilled survivors | 50 | 42 | 8 |
| Arithmetic of `results/summary.json` | 5 | 5 | 0 |

The measurements reproduce exactly: the re-run kill matrix is byte-identical to the
recorded one, and a runner I wrote myself gives the recorded verdict for all 423 mutants
of the six target modules. The disagreements are about wording and classification:

1. **url:20.1** ("outside the specification"): `url('http://%C4%81:b:c@example.com')` is
   a valid RFC 3986 URL, `True` on the original and a `ValidationError` on the mutant. A
   specification-conforming test kills it, with no `X` in the input.
2. **hostname:40.0** ("outside the specification"): `hostname('[X::1]:80')` is correctly
   rejected by the original and accepted by the mutant. The recorded reason ("differs only
   on inputs the original wrongly accepts") is false.
3. **hostname:40.1** ("outside the specification"): the same with
   `hostname('[2001:db8::X]:80')`.
4. **domain:101.0** ("outside the specification"): `domain('123.XXX')` is a valid name
   under a real top-level domain, `True` on the original and rejected by the mutant.
5. **url:109.0, url:109.3, url:125.0, url:125.3** ("equivalent", four items): equivalent
   only because recent CPython patch releases reject the input inside `urlsplit`. The
   library declares `requires-python = ">=3.11"`; on 3.11.0–3.11.3 all four change a
   verdict, and on 3.11.4–3.11.11, 3.12.0–3.12.8 and 3.13.0–3.13.1 three of them do
   (from the CPython source, a run on 3.10.0 and a simulation; none of these releases is
   installed here). On the interpreter used for the measurements (3.13.9) no input
   separates them.
6. **Cross-check** ("compares the verdict of every single mutant"): it compares, per
   verdict, the sorted list of changed-line texts. For 9 of the 140 mutants this shows only
   that the same number survive, not which ones.

None of this changes the 69 kills or the 88.2%. If the four interpreter-dependent
mutants are not counted as equivalent, the adjusted score is 94.7% instead of 95.6%.

## Method

Everything below was run on this machine (Windows 11, venv Python 3.13.9, pytest 9.2.0,
mutmut 2.5.1) from the repository root, with `G33_WORK=C:/g33work/review-a` and
`PYTHONUTF8=1`. My helper scripts and logs are in `C:/g33work/review-a/` (outside the
repository); the only file I wrote in the repository is this report.

What I ran:

- **Kill matrix.** Copied `results/killmatrix.json` to the scratch directory, ran
  `python -m pipeline.killmatrix --workers 6` (200 s), compared, copied the file back and
  confirmed with `cmp` and SHA-256 that it is identical to the copy.
- **Every test on every survivor.** My own driver around `pipeline.killmatrix.kill_matrix`
  with the test selection switched off (all 855 tests against each of the 119 survivors,
  1,041 s), output to the scratch directory.
- **Baseline of the six target modules, independently.** A script of mine that does not use
  `pipeline/pool.py` or `pipeline/baseline.py`: own copies of the target, the mutated file
  written by the script, `python -m pytest -x -q -p no:cacheprovider .` started directly,
  verdict from the exit code; all 423 mutants, 6 workers, 215 s. In addition 60 mutants
  (30 recorded killed, 30 survived, random with a fixed seed) through `pool.py`.
- **Runner checks.** A script that builds a `Pool`, applies `domain:20.0`, and runs a test
  that prints the file of the imported module and asserts that the *running* class
  contains the mutated value; the same test on the clean and on the restored copy; a
  listing of `__pycache__` and `.pyc` in the copy; pytest started with a missing path,
  with a file without tests, with a syntax error in a module, and with a 2-second timeout.
- **The 50 survivors.** For each one I read the diff and the surrounding code and ran
  `python -m pipeline.probe` with 1 to 6 expressions (200 expressions for the 50 mutants,
  plus repeats with `PYVLD_CACHE_TLD=True` for seven mutants). For every mutant recorded as
  equivalent I also ran a deterministic fuzz through my own differential harness (original
  and mutant in separate processes, 1,100 to 6,000 distinct generated inputs per public
  function that can reach the mutated module: 59 runs). For the four mutants that add
  characters to a regular-expression class I compared exhaustively: every code point
  U+0000–U+10FFFF as a URL path character, and code points U+0000–U+2FFF in ten label
  positions with four flag settings for `domain`. For the ten marker-only mutants I
  compared 5,455 cases (every entry of `_tld.txt` in both cases, about 2,500 random labels,
  120 near-misses, and `hostname` and `url` with each popular TLD).
- **Other interpreters.** The same harness with Python 3.10.0 and Python 3.12.9, both
  already installed on this machine, for the four `url` bracket mutants. I read
  `Lib/urllib/parse.py` of CPython at the tags v3.11.0, v3.11.3, v3.11.4, v3.11.9,
  v3.11.10–v3.11.14, v3.12.0, v3.12.8, v3.12.9, v3.13.0, v3.13.1, v3.13.2 and v3.14.0 on
  GitHub. For the releases in between I simulated the older check on 3.13.9 by replacing
  `urllib.parse._check_bracketed_netloc` with the two lines of v3.12.0
  (`bracketed_host = netloc.partition('[')[2].partition(']')[0]` and
  `_check_bracketed_host(bracketed_host)`).
- **Arithmetic.** Recomputed every headline number from
  `results/mutation/baseline/*.json`, `results/killmatrix.json` and
  `docs/survivor-triage.json` with my own script, and compared the recorded mutant ids and
  changed lines with what mutmut 2.5.1 generates now.
- **Standards.** RFC 3986, RFC 1123, RFC 1035, RFC 3696 from rfc-editor.org.

What I did not check:

- I did not run `pipeline.baseline`, `pipeline.crosscheck` or the `mutmut` command line
  (as instructed). The verdicts `mutmut run` gave are therefore not re-verified; only the
  project's runner is. The 2,355 mutants of the other 23 modules were not re-run.
- No Python 3.11.x, 3.12.0–3.12.8 or 3.13.0–3.13.1 is installed here. What I say about
  them rests on the CPython source at those tags, on a real run with 3.10.0 (which the
  library does not support, but whose `urlsplit` treats brackets the same way as
  3.11.0–3.11.3), and on a simulation for the middle range; each row says which.
- Equivalence is argued from the code and tested, not proved.
- No git commands, so "recorded" means the file in the working copy when I started.
  `report/report.md` and `docs/progress.md` were changed by another job while I worked; I
  re-read the sentences I quote afterwards.
- Linux, the CI run history, the correctness of the 69 killing tests, the findings, the
  coverage numbers and the LLM funnel numbers are outside this review.

## Results

Abbreviations: **VE** = the call returns a `ValidationError`; **T** = it returns `True`;
"x / y" = result on the original / on the mutant.

### Task 1 – Do the measurements reproduce?

| Item | Recorded | Verdict | Evidence |
|---|---|---|---|
| Kill matrix (`results/killmatrix.json`) | 855 passing tests, 119 survivors, 69 killed | AGREE | Re-run with 6 workers: SHA-256 of the new file equals that of the copy (`ef4bbcf5…5881e`), so every mutant has the same set of killing tests and even the path separators are the same. File restored; `cmp` reports no difference. |
| Baseline verdicts of the six target modules | 423 mutants, 304 killed, 119 survived | AGREE | My own runner (no `pool.py`): 423 of 423 verdicts identical, exit codes 0 (119) and 1 (304) only, no timeout. The 60-mutant sample through `pool.py`: 60 of 60 identical. Clean suite: `1574 passed`. |
| Cross-check: "compares the verdict of every single mutant … all 140 identical" (report §2.1, README) | per-mutant comparison | DISAGREE | See below. |

**What `pipeline/crosscheck.py` really compares.** `mutmut_cli()` collects, for each verdict
that mutmut reports, the pair (text of the removed lines, text of the added lines) from
`mutmut show`, and `ours()` builds the same pairs from the recorded baseline. `main()`
then tests `sorted(cli_killed) == mine["killed"]` and the same for the survivors. The
line number is not part of the key, so two mutants with the same changed text are
interchangeable. In the three modules 31 of the 140 mutants share their pair with another
mutant. Where all mutants of such a group have the same verdict, equal lists still pin
down every verdict; that covers 131 mutants. Three groups have mixed verdicts:

| Group (same changed text) | Recorded verdicts |
|---|---|
| `email:59.0`, `email:65.0`, `email:72.0` (`return False` → `return True`) | killed, killed, survived |
| `hostname:38.1`, `hostname:44.1` (`rsplit(":", 1)` → `rsplit(":", 2)`) | killed, survived |
| `ip_address:86.0`, `94.0`, `131.0`, `139.0` (`return False` → `return True`) | survived, killed, survived, killed |

For these 9 mutants the cross-check proves that mutmut and the runner agree on *how many*
of each group survive, not on *which*. I re-ran the nine with my own runner and got the
recorded verdict for each, so I have no reason to think a verdict is wrong; the claim is
simply stronger than the check. Two further limits: the cross-check covers 3 of the 6
target modules and only the baseline, not the kill matrix (the report says so), and
`results/crosscheck.json` stores counts and a flag, so it cannot be re-verified without
running mutmut again.

### Task 2 – Is the runner sound?

"Not real" means I found no way for the risk to produce a wrong verdict in the recorded
data.

| Risk | Real? | Verdict | Evidence |
|---|---|---|---|
| R1 Mutant not applied, or another copy of the library imported | Not real | AGREE | With `domain:20.0` applied, a test asserting `"XXCOMXX" in _IanaTLD._popular_cache` passes and prints `…\review-a\verify\0\src\validators\domain.py`; it fails on the clean copy and again after `restore`. The venv has no installed `validators` distribution. |
| R2 Stale bytecode | Not real | AGREE | `PYTHONDONTWRITEBYTECODE=1`, copies are made without `__pycache__`; after five pytest runs the copy contains no `__pycache__` directory and no `.pyc` file. |
| R3 Restore fails or a mutant leaks into the next job | Not real | AGREE | `restore` is in a `finally`; any exception stops the whole run (`Pool.map` re-raises). Restored text equals the original. A leak would make verdicts depend on job order, yet the recorded matrix, my re-run and the all-tests run agree mutant for mutant, and so does the baseline run of my own runner. Cosmetic: the target files have CRLF on this checkout and are restored with LF. |
| R4 Exit codes misread | Not real | AGREE | 0 → pass, 1 and 2 → fail, anything else raises. Observed: missing path → exit 4 → `error`; file without tests → exit 5 → `error`; module with a syntax error → exit 2 → `fail`. All 1,080 recorded kills have exit code 1. Latent: pytest also returns 2 for an interrupted session, which would count as a kill. |
| R5 Timeouts counted wrongly | Not real | AGREE | No timeout in the 2,778 baseline records or the 119 kill-matrix runs. Slowest recorded target run 14.0 s against a 90 s limit; 3.9 s in my sample. A forced 2 s timeout returns `timeout` after 2.5 s and the copy is usable afterwards. |
| R6 A strict-xfail test that passes on a mutant counts as a kill | Real, by design, disclosed | AGREE | Four mutants are killed only by tests that are not in `tests`: `email:63.3`, `url:78.0`, `url:82.0`, `url:82.1`. Re-run: the nine such test ids are `skipped type=pytest.xfail` on the original, and the four runs fail with `[XPASS(strict)]`. So "4 of the 69" is right. Within the specification track 6 of its 51 kills rest only on xfail tests (these four plus `url:78.1` and `url:78.2`, which the LLM track kills with a passing test), as the report says. Counting only tests that pass on the original: 65 killed, 87.2%, adjusted 94.6%. |
| R7 Test selection by `config.importers` misses a module | Not real | AGREE | Every test on every survivor: 69 killed, and the set of killing tests is identical to the recorded matrix for all 119. The 12 test files import only the validators of their own module; `importers` matches the `from .x import` lines of the six modules. |
| R8 Random or order-dependent tests | Not real | AGREE | `tests/conftest.py` sets `derandomize=True, database=None, deadline=None`; the runner sets `PYTHONHASHSEED=0`. Recorded matrix, re-run and all-tests run agree. |
| R9 Wrong list of passing tests or wrong attribution | Not real | AGREE | 855 ids pass on the original (798 specification, 57 LLM), equal to `results/tests.json`. Latent: a timeout or collection error in the kill matrix would be credited to both tracks (`evaluate.killers`); none occurred. |
| R10 Recorded mutants differ from what mutmut generates | Not real | AGREE | The 423 recorded ids and their changed lines equal the output of `mutmut.list_mutations` / `mutmut.mutate` now. |

### Task 3 – The 50 survivors

**Recorded as equivalent (33).**

| Mutant | Verdict | Evidence |
|---|---|---|
| email:61.1 | AGREE | `rsplit("@", 2)` after `count("@") == 1`. `email('someone@example.com')` T / T; `email('a@b@example.com')` VE / VE. Fuzz: 4,046 inputs, 0 differ. |
| url:14.0 | AGREE | Only `@lru_cache` on `_username_regex` is removed. `url('http://user:pw@example.com')` T / T; four different user names in one process `[True]*4` on both. Fuzz: 5,985 inputs, 0 differ. |
| url:27.0 | AGREE | The same for `_path_regex`. `url('http://example.com/a<b')` VE / VE. Fuzz 0 differ. |
| url:33.1 | AGREE | The added `X` falls inside a character class that has `a-z` with `re.IGNORECASE`. All 1,114,112 code points as a path character: 0 differ. `url('http://example.com/\U0001F5FFXX\U0001F600')` T / T. |
| url:35.1 | AGREE | As url:33.1; all code points, 0 differ. `url('http://example.com/\U0001F650')` VE / VE. |
| url:84.1 | AGREE | The line runs only with exactly one `:`. `url('http://:pw@example.com')` T / T; `url('http://user:@example.com')` T / T. Fuzz 0 differ. |
| url:86.1 | AGREE | `urlsplit` ends the netloc at the first `/`, so the original check is always true and `"XX/XX"` can never occur. `url('http://user:XX/XX@example.com')` VE / VE; `url('http://user:XX%2FXX@example.com')` T / T. Fuzz 0 differ. |
| url:86.2 | AGREE | The same for `?`. `url('http://user:XX?XX@example.com')` VE / VE; `…XX%3FXX…` T / T. |
| url:86.3 | AGREE | The same for `#`. `url('http://user:XX#XX@example.com')` VE / VE; `…XX%23XX…` T / T. |
| url:86.4 | AGREE | A second `@` is rejected at line 102. `url('http://user:XX@XX@example.com')` VE / VE; `…XX%40XX…` T / T. |
| url:109.0 | **DISAGREE** (as worded) | 3.13.9 and 3.12.9: `url('http://[X::1]/')` VE / VE (`urlsplit` raises); fuzz 0 differ. Python 3.10.0: VE / **T**. CPython v3.11.0 and v3.11.3 have the same `urlsplit` bracket code as 3.10 (no check of the bracketed host). |
| url:109.3 | **DISAGREE** (as worded) | 3.13.9: `url('http://[::1]]/')` VE / VE. Python 3.10.0: VE / **T**. With the check of v3.11.4–v3.11.11, v3.12.0–v3.12.8, v3.13.0–v3.13.1 (simulated): VE / **T**. |
| url:120.1 | AGREE | Exactly one `@` at this line. `url('http://u:p@example.com')` T / T; `url('http://a@b@example.com')` VE / VE. Fuzz 0 differ. |
| url:125.0 | **DISAGREE** (as worded) | 3.13.9: `url('http://u@[X::1]/')` VE / VE. Python 3.10.0: VE / **T**. Middle range (simulated): `url('http://[::1]@[X::1]/')` VE / **T**. |
| url:125.3 | **DISAGREE** (as worded) | 3.13.9: `url('http://u@[::1]]/')` VE / VE. Python 3.10.0: VE / **T**. Middle range (simulated): VE / **T**. |
| url:142.0 | AGREE | `optional_segments` is `True` when the line runs. `url('http://example.com/a<b?x=1')` VE / VE; `url('http://example.com/ok')` T / T. Fuzz 0 differ. |
| url:153.0 | AGREE, reason too strong | For a `bool` `strict_query` the `except TypeError` branch cannot run: `url('http://example.com/?a')` VE / VE. It is not unreachable "on Python ≥ 3.9.2": with an object whose truth test raises `TypeError`, `url('http://example.com/?a=1&', strict_query=obj)` is VE / **T**. |
| url:154.0 | AGREE, reason too strong | As url:153.0. Reached only by an object that raises `TypeError` on its first truth test and not later: `url('http://example.com/a<b?a=1&', strict_query=obj)` VE / **T**. |
| url:154.1 | AGREE, reason too strong | The same input: VE / **T**. |
| url:154.2 | AGREE, reason too strong | `url('http://example.com/?a=1&', strict_query=obj)` T / **VE**. |
| hostname:15.0 | AGREE | Only `@lru_cache` on `_port_regex`. `hostname('example.com:65536')` VE / VE. Fuzz: 3,828 `hostname`, 2,000 `url`, 1,388 `email` inputs, 0 differ. |
| hostname:24.0 | AGREE | Only `@lru_cache` on `_simple_hostname_regex`. `hostname('-bad')` VE / VE. Fuzz 0 differ. |
| hostname:44.1 | AGREE | The branch requires exactly one `:`. `hostname('example.com:80')` T / T; `hostname('a:b:80')` VE / VE. Fuzz 0 differ. |
| domain:26.0 | AGREE | The extra entry is the header line `# Version 2026102100, Last Updated …`; the lookup key is upper-cased and the header has lower-case letters, so they can never be equal. `domain('example.version', consider_tld=True)` VE / VE, also with `PYVLD_CACHE_TLD=True`. Fuzz: 3,197 inputs in each environment, 0 differ. |
| domain:35.0 | AGREE | Both paths read the same file. `[bool(domain(d, consider_tld=True)) for d in ['example.museum','example.zzzz','example.museum','example.com']]` is `[True, False, True, True]` on both, with and without `PYVLD_CACHE_TLD=True`. Fuzz 0 differ in both. |
| domain:35.1 | AGREE | As domain:35.0. |
| domain:35.2 | AGREE | As domain:35.0. |
| domain:101.2 | AGREE | `rsplit(".", n)[-1]` is the text after the last dot for every n ≥ 1. `domain('a.1.2')` VE / VE; `domain('a.b.1.com')` T / T. Fuzz 0 differ. |
| domain:106.0 | AGREE | The added `X` falls inside classes that have `a-z` with `re.IGNORECASE`; `-X` after `0-9` is a literal hyphen. Exhaustive (1,920 blocks of 256 code points): 0 differ. `domain('a-X.example.com', rfc_2782=True)` T / T. |
| domain:106.1 | AGREE | As domain:106.0, for `rfc_2782=False`. `domain('a_b.example.com')` VE / VE. Exhaustive 0 differ. |
| domain:116.3 | AGREE | As domain:101.2. `domain('a.com.zzzz', consider_tld=True)` VE / VE; `domain('a.zzzz.com', consider_tld=True)` T / T. |
| ip_address:90.0 | AGREE | The `ValueError` is caught three lines below (line 93) and turned into `False`. `ipv4('1.1.1.1', strict=True)` has the same repr and no `reason` on both; with `r_ve=True` the same exception text. Fuzz: 1,275 `ipv4`, 1,140 `ipv6`, 1,366 `hostname` inputs, 0 differ. |
| ip_address:135.0 | AGREE | The same for `ipv6('::1', strict=True)`. |

The interpreter dependence of the four `url` mutants in detail. Lines 109 and 125 strip the
brackets of an IPv6 host. Whether a malformed bracketed host reaches them depends on
Python's `urlsplit`:

| CPython | `urlsplit` on a bracketed host | 109.0 | 109.3 | 125.0 | 125.3 | How I know |
|---|---|---|---|---|---|---|
| 3.11.0–3.11.3 | only checks that `[` and `]` both occur | differs | differs | differs | differs | source at v3.11.0 and v3.11.3; real run on 3.10.0, whose code is the same here |
| 3.11.4–3.11.11, 3.12.0–3.12.8, 3.13.0–3.13.1 | validates the text between the first `[` and the first `]` | same | differs | differs | differs | source at the tags listed in Method; simulation on 3.13.9 with those two lines |
| 3.11.12+, 3.12.9+, 3.13.2+, 3.14 | `_check_bracketed_netloc`: nothing before `[`, only `:port` after `]` | same | same | same | same | real runs on 3.12.9 and 3.13.9 |

`target/validators/pyproject.toml` line 35 says `requires-python = ">=3.11"`, and the
category is defined as "No input changes any verdict on a supported Python version". By
that definition the four are not equivalent. On the interpreter of the measurements, and
on the `3.13` that CI installs, they cannot be killed.

**Recorded as marker-only (10).**

Each mutant replaces one entry of the exact-match set `_popular_cache`, e.g. `"COM"` by
`"XXCOMXX"`. The real TLD is then looked up in `_tld.txt` and still found, so the only
label whose verdict changes is the marker itself. For every row I ran five probe
expressions and the 5,455-case comparison described in Method (every IANA TLD in both
cases, about 2,500 random labels, near-misses such as `xcomx`, `xxcom`, `comxx`,
`xxxcomxxx`); in each of the ten runs exactly two cases differ, the marker label in lower
and in upper case. So a distinguishing input exists for each, and none exists without
the `XX` marker.

| Mutant | Verdict | Distinguishing input (original / mutant) | Same on both |
|---|---|---|---|
| domain:20.0 | AGREE | `domain('example.xxcomxx', consider_tld=True)` VE / T | `example.com`, `example.COM`, `example.xcomx`; also with `PYVLD_CACHE_TLD=True` |
| domain:20.1 | AGREE | `domain('example.xxorgxx', consider_tld=True)` VE / T | `example.org`, `example.ORG`, `example.xorgx` |
| domain:20.2 | AGREE | `domain('example.xxruxx', consider_tld=True)` VE / T | `example.ru`, `example.RU`, `example.xrux` |
| domain:20.3 | AGREE | `domain('example.xxdexx', consider_tld=True)` VE / T | `example.de`, `example.DE`, `example.xdex` |
| domain:20.4 | AGREE | `domain('example.xxnetxx', consider_tld=True)` VE / T | `example.net`, `example.NET`, `example.xnetx` |
| domain:20.5 | AGREE | `domain('example.xxbrxx', consider_tld=True)` VE / T | `example.br`, `example.BR`, `example.xbrx` |
| domain:20.6 | AGREE | `domain('example.xxukxx', consider_tld=True)` VE / T | `example.uk`, `example.UK`, `example.xukx` |
| domain:20.7 | AGREE | `domain('example.xxjpxx', consider_tld=True)` VE / T | `example.jp`, `example.JP`, `example.xjpx` |
| domain:20.8 | AGREE | `domain('example.xxfrxx', consider_tld=True)` VE / T | `example.fr`, `example.FR`, `example.xfrx` |
| domain:20.9 | AGREE | `domain('example.xxitxx', consider_tld=True)` VE / T | `example.it`, `example.IT`, `example.xitx` |

**Recorded as outside the specification (7).**

| Mutant | Verdict | Evidence |
|---|---|---|
| url:20.1 | **DISAGREE** | `url('http://%C4%81:b:c@example.com')` T / VE. RFC 3986 §3.2.1: `userinfo = *( unreserved / pct-encoded / sub-delims / ":" )`, so this ASCII-only URL is valid and the original is right. The model's rejected test used a raw `ā`; this one does not, and it contains no `X`. |
| hostname:40.0 | **DISAGREE** | `hostname('[X::1]:80')` VE / T, also `hostname('[X2001:db8::1]:80')` VE / T. RFC 3986 §3.2.2: `IP-literal = "[" ( IPv6address / IPvFuture ) "]"` with `h16 = 1*4HEXDIG`; the docstring itself shows `hostname("[0:&:b:c:@:e:f::]:9999")` as invalid. The recorded inputs `'[X]:80'` and `'X]:80'` (T / VE) are only one of two directions. Every distinguishing input needs a capital `X`. |
| hostname:40.1 | **DISAGREE** | `hostname('[2001:db8::X]:80')` VE / T, `hostname('[::1X]:80')` VE / T. Same rule. This is the input shape of the accepted LLM test `test_kill_email_70_1` (`email("user@[2001:db8::X]", ipv6_address=True)`). Needs a capital `X`. |
| domain:36.0 | AGREE | Default environment: `[True, False, True, True]` on both. With `PYVLD_CACHE_TLD=True`: original unchanged, mutant `[False, False, False, True]`. The variable occurs in the pinned tree only in `domain.py` line 35 (no documentation, no upstream test). A test that sets the variable would kill it; leaving that out is a policy choice, not a necessity. |
| domain:39.0 | AGREE | As domain:36.0; with the variable set the mutant gives `[False, True, False, True]`. |
| domain:101.0 | **DISAGREE** | `domain('123.XXX')` T / VE, also with `consider_tld=True` (`XXX` is in `_tld.txt`), and `domain('123.XX')` T / VE. RFC 1123 §2.1: "a segment of a host domain name is now allowed to begin with a digit and could legally be entirely numeric … at least the highest-level component label will be alphabetic"; RFC 1035 §2.3.1: "no significance is attached to the case". The rejection of the model's `example.1X` (R4) is right, but the standards do not leave `123.XXX` open. Needs capital `X` at the end of the name. |
| domain:135.0 | AGREE | Only the text of `reason` differs: `'Unable to encode/decode …'` against `'XXUnable to encode/decode …XX'` for `domain('a' * 64 + '.com')`; `bool(...)` is `False` on both. The docstring documents the `UnicodeError`, not its wording. |

### Arithmetic of `results/summary.json`

| Number | Recorded | Verdict | Recomputed from the raw files |
|---|---|---|---|
| Mutants in the six modules | 423 | AGREE | 47 + 120 + 52 + 82 + 41 + 81 records; the same ids as mutmut generates now. |
| Baseline survivors | 119 | AGREE | 16 + 53 + 14 + 29 + 6 + 1 records with `status: survived`; 304 killed. |
| Survivors killed by our tests | 69 | AGREE | 15 + 33 + 9 + 7 + 4 + 1 non-empty entries of `killmatrix.json`; 51 by the specification track, 65 by the LLM track, 47 by both, 4 and 18 by one only. |
| Mutation score | 88.2% | AGREE | (304 + 69) / 423 = 0.8818. Baseline 304 / 423 = 71.9%; with the specification track 355 / 423 = 83.9%; with the LLM track 369 / 423 = 87.2%. |
| Adjusted score | 95.6% | AGREE (arithmetic) | 373 / (423 − 33) = 0.9564; share of non-equivalent survivors killed 69 / 86 = 80.2%. The 33 is the count I dispute for four mutants: with 29 it is 373 / 394 = 94.7% and 69 / 90 = 76.7%. |

Also consistent: every per-module row of `summary.json`; the library totals (29 modules,
2,778 mutants, 1,080 killed, 38.9%); 855 passing tests; the 50 unkilled survivors are
exactly the 50 keys of `docs/survivor-triage.json` (33 + 10 + 7).

## Disagreements and proposed changes

**1. url:20.1 – a specification-conforming test kills it.**
`docs/survivor-triage.json`: the category "outside the specification" and the reason "the
only test found was rejected in review" no longer hold. Either add a test with
`assert url("http://%C4%81:b:c@example.com")` (then 70 survivors are killed: 88.4%,
adjusted 95.9%), or keep the mutant unkilled and record it as "killable, no test written"
with this input. It should not go into `tests/spec/` silently, because that track is
described as designed without mutation results; a clearly labelled extra file or a third
prompt to the model would keep the comparison clean. `report/report.md` §4.5 ("or where
the only test found was rejected in review") needs the matching change.

**2. hostname:40.0 and hostname:40.1 – the recorded reason is false.**
`llm/review_decisions.py`, `CONFIRMED_NOTES["hostname:40.0#a1"]` and
`["hostname:40.1#a1"]` say the versions differ only on inputs the original wrongly
accepts. They also differ on `'[X::1]:80'` and `'[2001:db8::X]:80'`, which the original
rejects correctly. The two `NO_SPEC_TEST` claims should be recorded as refuted (then four
of the six such claims are confirmed, not six), and `llm/review.json`, `llm/REVIEW.md`
and the numbers derived from them regenerated. In `docs/survivor-triage.json` the two
belong either with the marker-only group, whose definition would then have to read "the
only inputs that tell the mutant apart contain a capital `X` put there by mutmut", or
they get tests. The LLM track already contains accepted tests of exactly this kind
(`test_kill_email_70_0`, `test_kill_email_70_1`), so leaving these two out as "outside
the specification" is inconsistent. `report/report.md` §4.5 ("on inputs where the
original itself is wrong") needs the matching change.

**3. domain:101.0 – a valid name separates the versions.**
`docs/survivor-triage.json`: replace the reason; the R4 rejection of `example.1X` stays,
but `domain("123.XXX")` is valid under RFC 1123 §2.1 and kills the mutant. Same choice as
in point 2: marker-only with the wider definition, or a test.

If points 1 to 3 are all resolved with tests: 73 killed, 89.1%, adjusted 96.7%.
If they are resolved by reclassification only: the counts become equivalent 33,
marker-only 13, outside the specification 3, killable 1, and no score changes.

**4. url:109.0, url:109.3, url:125.0, url:125.3 – equivalent only on patched interpreters.**
`docs/survivor-triage.json`: the definition "on a supported Python version" and the four
reasons ("urlsplit already rejects …") are true from CPython 3.11.12, 3.12.9 and 3.13.2
on, not for every version that `requires-python = ">=3.11"` admits. Proposed wording for
the four reasons: "equivalent on CPython 3.11.12+, 3.12.9+, 3.13.2+ (including the
3.13.9 used here), where `urlsplit` rejects the input; on earlier 3.11–3.13 releases
`url('http://[X::1]/')` or `url('http://[::1]]/')` separates the versions". Then either
keep them in the equivalent count with that qualification stated next to the 95.6% in
`README.md` and `report/report.md` §4.2 and §4.5, or move them to a category of their own
and report 94.7%. The sentence in §4.4 that the repair-round claims "held up in review"
should carry the same qualification, since these four are those claims.

**5. Cross-check wording.**
`report/report.md` §2.1 ("compares the verdict of every single mutant with ours") and
`README.md` ("compares every verdict: all 140 are identical"): either change to "compares,
for each verdict, the list of changes mutmut made; this fixes the verdict of 131 of the
140 mutants individually and the number of survivors in the remaining three groups", or
make the check per mutant. The second is a small change in `pipeline/crosscheck.py`: take
the line number from the `@@` header that `mutmut show` prints and use (line, old, new) as
the key in both `mutmut_cli()` and `ours()`; it needs one more run of the cross-check.

**Smaller points (no disagreement with a verdict).**

- `docs/survivor-triage.json`, url:153.0 and url:154.0–154.2, and `UNREACHABLE` in
  `llm/review_decisions.py`: "unreachable on Python ≥ 3.9.2" should read "unreachable when
  `strict_query` is a `bool`, as documented". An argument whose truth test raises
  `TypeError` reaches the branch and separates all four.
- `README.md` states "kill 69 of the 119 survivors" without the note the report has: four
  of the 69 are killed only because a strict-xfail test unexpectedly passes. With passing
  tests alone the figures are 65, 87.2% and 94.6%.
- `pipeline/evaluate.py`, `killers()`: a timeout or a collection error in the kill matrix
  is credited to both tracks. It did not happen, but it would inflate "killed by both".
- `pipeline/pool.py`, `run_pytest()`: exit code 2 is treated as a kill. pytest uses it for
  collection errors and for an interrupted session alike; the baseline has no such record.
- domain:36.0 and domain:39.0: a test using `monkeypatch.setenv("PYVLD_CACHE_TLD", "True")`
  kills both and would also cover the two `domain` branches that the report calls not
  reachable through documented behaviour. Whether an undocumented switch is in scope is
  the team's decision; the report should say that it is a decision.
- `.github/workflows/ci.yml` with `pipeline/evaluate.py --check-regression`: the mutation
  job fails only when *fewer* survivors are killed than `results/summary.json` records. A
  run that kills a different set of the same size passes. (Read from the files; I did not
  look at any CI run.)
