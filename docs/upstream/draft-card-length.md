**Title:** card: `card_number()` accepts numbers of any length

### Describe the bug

`card_number()` checks the Luhn sum and nothing else, so a string of digits of any length
is accepted. (Non-ASCII digits are a separate problem and already reported in #567.)

```python
>>> from validators import card_number

# no minimum length
>>> card_number("0")
True
>>> card_number("18")
True

# no maximum length (20 digits)
>>> card_number("62123456789012345676")
True
```

### Expected

`ValidationError` in all three cases. A primary account number has at most 19 digits and
consists of an issuer identification number, an account identifier and a check digit, so
it has at least 8 digits (10 since the 2017 edition of ISO/IEC 7812-1). We could not read
the standard itself; these figures are from public summaries of it.

### Cause

The length of `value` is never checked before the checksum.

### Suggested fix

Require a length of 8 to 19 before the checksum. The brand validators already check
their own length. We can open a pull request with tests.

### Environment

validators 0.36.0 (`master` at 22786cc), Python 3.13.

---
Found while writing specification-based tests for a university software-testing course
project (NYCU). The analysis and this text were prepared with the help of an AI assistant
(Claude Code).
