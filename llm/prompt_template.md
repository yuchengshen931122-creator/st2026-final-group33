You are improving the test suite of the open-source Python library `validators`.

A mutation testing tool (mutmut) changed one line of `src/validators/{module}.py`. The
whole existing test suite still passes on the changed code, so no existing test checks
the behaviour that this line implements.

## Original source of `src/validators/{module}.py`

```python
{source}
```

## The surviving mutant `{mutant_id}`

Unified diff, `-` is the original line and `+` is the mutated line:

```diff
{diff}
```

## The existing tests for this module (`{test_file}`)

```python
{tests}
```

## Your task

Write ONE pytest test function that passes on the original code and fails on the
mutated code.

Rules:

1. Assert documented, intended behaviour through the public API. Decide what the correct
   result is from the docstrings and the standards they cite, not from what the code
   happens to do. If the only inputs that tell the two versions apart rely on behaviour
   that is undocumented or contradicts the standard, say so instead of writing a test
   (see "Other answers" below).
2. Do not use private names (a leading underscore), monkeypatching, mocks, the network,
   the clock, or randomness.
3. Name the function exactly `{test_name}` and give it a one-line docstring that states
   the rule being checked.
4. Use the same import style as the existing tests (`from validators import ...`).
   A validator returns `True` for a valid value and a falsy `ValidationError` object
   for an invalid one; it does not raise.
5. Keep it short: one input (or a few closely related inputs) and its expected verdict.

## Answer format

Answer with exactly one of the following and nothing else:

- a single fenced `python` code block that contains the complete test file content
  (imports and the one test function); or
- one line starting with `EQUIVALENT:` followed by a short justification, if no input can
  make the original and the mutant behave differently; or
- one line starting with `NO_SPEC_TEST:` followed by a short justification, if the
  two versions differ only on undocumented or non-standard behaviour.
