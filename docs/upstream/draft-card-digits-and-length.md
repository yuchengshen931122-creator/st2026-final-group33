**Title:** card: `card_number()` accepts non-ASCII digits and numbers of any length

### Describe the bug

`card_number()` checks the Luhn sum and nothing else, so three kinds of strings that are
not card numbers are accepted. The brand validators inherit the first one.

```python
>>> from validators import card_number, visa

# 1. Unicode digits that are not 0-9 (fullwidth, Arabic-Indic, ...): int() accepts them
>>> card_number("４５３９５７８７６３６２１４８６")          # fullwidth
True
>>> visa("4" + "٥٣٩٥٧٨٧٦٣٦٢١٤٨٦")                    # ASCII "4", then Arabic-Indic digits
True

# 2. no minimum length
>>> card_number("0")
True
>>> card_number("18")
True

# 3. no maximum length (20 digits)
>>> card_number("62123456789012345676")
True
```

### Expected

`ValidationError` in all cases. ISO/IEC 7812-1 defines a primary account number as
decimal digits 0-9, at most 19 of them, made of an issuer identification number, an
account identifier and a check digit (so at least 8 digits; 10 since the 2017 edition).

### Cause

`digits = list(map(int, value))`: `int("４")` is `4` for every Unicode decimal digit, and
the length of `value` is never checked.

### Suggested fix

Require ASCII digits and a length of 8 to 19 before the checksum, for example
`re.fullmatch(r"[0-9]{8,19}", value)`. The brand validators already check their own
length, so only the character set changes for them. We can open a pull request with
tests.

### Environment

validators 0.36.0 (`master` at 22786cc), Python 3.13.

---
Found while writing specification-based tests for a university software-testing course
project (NYCU). The analysis and this text were prepared with the help of an AI assistant
(Claude Code).
