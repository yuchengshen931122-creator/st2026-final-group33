## card

**Functions under test:** `card_number(value: str, /)`, `visa(value: str, /)`, `mastercard(value: str, /)`, `amex(value: str, /)`, `unionpay(value: str, /)`, `diners(value: str, /)`, `jcb(value: str, /)`, `discover(value: str, /)`, `mir(value: str, /)` (one positional string, no flags)
**Specification sources:** docstrings ("valid generic card number ... based on Luhn's algorithm", "valid <brand> card number"); ISO/IEC 7812-1:2017 clause 4.1 (PAN = IIN + individual account number + check digit), clause 4.4 and Annex B (normative, Luhn formula), Foreword ("minimum length of a PAN to 10 digits (from 8 digits)"); ISO/IEC 7812-1:2015 clause 3.8 (PAN: "number consisting of a maximum of 19 digits"); published issuer prefixes / lengths: Visa 4 / 16; Mastercard 51-55, 2221-2720 / 16; Amex 34, 37 / 15; UnionPay 62 / 16; Diners 30, 36, 38, 39 / 14 or 16; JCB 3528-3589 / 16; Discover 6011, 644-649, 65 / 16; Mir 2200-2204 / 16. The library itself cites only the Luhn algorithm; ISO/IEC 7812-1 is the reference the team chose. The standard is not freely available: its clause numbers and quotations here come from the publisher's preview and from secondary sources and were not checked against the full text.

### Input model
| Characteristic | Partitions |
|---|---|
| Character repertoire of `value` | ASCII digits only; empty or blank (invalid); ASCII letter (invalid); space or hyphen separators (invalid); surrounding whitespace, sign, decimal point (invalid); non-ASCII Unicode decimal digits (invalid); other Unicode numerals (invalid) |
| PAN length (`card_number`) | 1-7 (invalid); 8-9 (depends on the edition, see Open questions); 10-19; 20 or more (invalid) |
| Check digit (Luhn) | correct; off by 1..9 (invalid); one body digit substituted (invalid); adjacent digits transposed (invalid) |
| Value of the check digit | 0 (modulo-10 wrap); 1-9 |
| Leading digit | 0; 1-9 |
| Issuer prefix (brand validators) | inside the brand's range; just below (invalid); just above (invalid); another brand's (invalid) |
| Length (brand validators) | the brand's length(s); one shorter (invalid); one longer (invalid) |
| Generic validity (brand validators) | Luhn correct; Luhn wrong with the brand's prefix and length (invalid) |

### Equivalence classes
| ID | Class | Expected | Representative value | Covered by upstream? |
|---|---|---|---|---|
| CD-EP-01 | ASCII digits, length 10-19, correct check digit | valid | `4539578763621486` | yes |
| CD-EP-02 | leading digit 0 (a string, not an integer) | valid | `0123456789012347` | no |
| CD-EP-03 | check digit equal to 0 | valid | `5105105105105100` | no |
| CD-EP-04 | empty or blank string | invalid | `""`, `" "` | no |
| CD-EP-05 | ASCII letter among the digits | invalid | `4539578763a21486`, `51O51O51O51O51OO` | partly (trailing `X`) |
| CD-EP-06 | groups separated by spaces | invalid | `4539 5787 6362 1486` | no |
| CD-EP-07 | groups separated by hyphens | invalid | `4539-5787-6362-1486` | no |
| CD-EP-08 | leading / trailing space, trailing newline | invalid | `"4539578763621486\n"` | no |
| CD-EP-09 | sign or decimal point | invalid | `+4539578763621486`, `4539578763621486.0` | no |
| CD-EP-10 | non-ASCII Unicode decimal digits (fullwidth, Arabic-Indic), alone, mixed, or after the ASCII prefix in `visa` / `amex` / `mir` | invalid | U+FF14 U+FF15 ... for `45...` | no (BUG-CARD-1) |
| CD-EP-11 | Unicode numerals that are not decimal digits | invalid | U+00B2 or U+2463 in place of a digit | no |
| CD-EP-12 | check digit off by one | invalid | `4539578763621487`, `...485` | partly (off by 2 and 4) |
| CD-EP-13 | one body digit substituted | invalid | `4539578163621486` | no |
| CD-EP-14 | two adjacent digits transposed | invalid | `4593578763621486`, `4539578763621468` | no |
| CD-EP-15 | far below the minimum length (1-2 digits) | invalid | `0`, `18` | no (BUG-CARD-2) |
| CD-EP-16 | far above the maximum length (32 digits) | invalid | `4012888888881881` twice | no (BUG-CARD-3) |
| CD-EP-20 | Mastercard prefix inside a range, at digit roll-overs | valid | 53, 2229, 2230, 2299, 2300, 2500, 2699, 2700, 2719 | partly (55, 2223) |
| CD-EP-21 | Mastercard 2-series prefix above the range | invalid | `2800000000000008` | no |
| CD-EP-22 | Diners prefix x length combinations | valid | 30x14, 36x16, 38x14, 38x16, 39x14, 39x16 | partly (30x16, 36x14) |
| CD-EP-23 | Mir interior prefix | valid | `2202000000000002` | no (2200, 2204 only) |
| CD-EP-24 | brand prefix and length right, check digit wrong (all 8 brands) | invalid | `4000000000000003`, `340000000000008` | no |
| CD-EP-25 | valid number of another brand | invalid | `visa("2200123456789019")` | yes, except Mir given to `visa` |

### Boundary values
Test ids add `-in-<value>` / `-out-<value>` to the row id; every outside value is Luhn-valid.

| ID | Boundary (source) | Just inside | On / just outside | Expected |
|---|---|---|---|---|
| CD-BV-01 | minimum PAN length: 10 (7812-1:2017 cl. 4), 8 (2015 ed.) | 10 digits `4012888881` | 7 digits `4012886` | valid / invalid (BUG-CARD-2) |
| CD-BV-02 | maximum PAN length 19 (7812-1:2015 3.8) | 19 digits `6212345678901234569` | 20 digits `62123456789012345676` | valid / invalid (BUG-CARD-3) |
| CD-BV-03 | check digit wraps modulo 10 (Annex B) | `...5100` (CD-EP-03) | `...5101`, `...5109` | valid / invalid |
| CD-BV-04 | Visa first digit 4 | `4000...`, `4999...` | `3999...`, `5000...` | valid / invalid |
| CD-BV-05 | Visa length 16 | 16 (upstream) | 15, 17 | valid / invalid |
| CD-BV-06 | Mastercard 51-55 | 51, 55 | 50, 56 | valid / invalid |
| CD-BV-07 | Mastercard 2221-2720 | 2221, 2720 | 2220, 2721 | valid / invalid |
| CD-BV-08 | Mastercard length 16 | 16 (upstream) | 15, 17 | valid / invalid |
| CD-BV-09 | Amex 34 | 34 | 33, 35 | valid / invalid |
| CD-BV-10 | Amex 37 | 37 (upstream) | 36, 38 | valid / invalid |
| CD-BV-11 | Amex length 15 | 15 (upstream) | 14, 16 | valid / invalid |
| CD-BV-12 | UnionPay 62 | 62 (upstream) | 61, 63 | valid / invalid |
| CD-BV-13 | UnionPay length 16, lower side only | 16 (upstream) | 15 | valid / invalid |
| CD-BV-14 | Diners 30 | 30 (CD-EP-22) | 29, 31 | valid / invalid |
| CD-BV-15 | Diners 36 | 36 (CD-EP-22) | 35, 37 (14 digits) | valid / invalid |
| CD-BV-16 | Diners 38-39 | 38, 39 (CD-EP-22) | 37 (16 digits), 40 | valid / invalid |
| CD-BV-17 | Diners length 14 or 16 | 14, 16 (CD-EP-22) | 13, 15, 17 | valid / invalid |
| CD-BV-18 | JCB 3528-3589 | 3528, 3589 | 34.., 36.. (3527, 3590: open question) | valid / invalid |
| CD-BV-19 | JCB length 16 | 16 (upstream) | 15, 17 | valid / invalid |
| CD-BV-20 | Discover 644-649 | 644, 649 | 63 (643: open question) | valid / invalid |
| CD-BV-21 | Discover 65 | 650, 659 | 66 | valid / invalid |
| CD-BV-22 | Discover 6011 | 6011 (upstream) | 59, 61 (6010, 6012: open question) | valid / invalid |
| CD-BV-23 | Discover length 16 | 16 (upstream) | 15, 17 | valid / invalid |
| CD-BV-24 | Mir 2200-2204 | 2200, 2204 (upstream) | 2199, 2205 | valid / invalid |
| CD-BV-25 | Mir length 16 | 16 (upstream) | 15, 17 | valid / invalid |

### Flag interactions
None.

### Property-based tests
| ID | Property | Oracle |
|---|---|---|
| CD-PB-01 | a body of 9-18 ASCII digits followed by its check digit is accepted by `card_number` | own Luhn generator (Annex B, lookup-table form) |
| CD-PB-02 | replacing the check digit by any of the 9 other digits is rejected | same generator |
| CD-PB-03 | replacing any single digit by a different digit is rejected | Luhn detects every single-digit error |
| CD-PB-04 | swapping two adjacent, different digits is rejected, except the pair 0/9 | Luhn detects every adjacent transposition but 09 <-> 90 |
| CD-PB-05 | a generated number with a brand's prefix and length is accepted by that brand (8 brands) and by `card_number` | generator + the prefix / length table above |
| CD-PB-06 | such a number is accepted by exactly one brand validator | the issuer ranges are disjoint |
| CD-PB-07 | inserting one printable ASCII non-digit at any position is rejected | a PAN consists of digits only |

### Findings
| ID | Input | Specified (reference) | Actual | Test |
|---|---|---|---|---|
| BUG-CARD-1 | `card_number("4539578763621486".translate({c: c + 0xFEE0 for c in range(48, 58)}))` (fullwidth digits; same with Arabic-Indic digits, and after an ASCII prefix in `visa`, `amex`, `mir`) | invalid: a PAN is a "number consisting of a maximum of 19 digits" (ISO/IEC 7812-1:2015 3.8, 4.1), the decimal digits 0-9 on which Annex B computes | `True` (`int()` converts any Unicode `Nd` character; `visa` itself rejects a fullwidth leading 4) | `test_card_number_rejects_non_ascii_decimal_digits`, `test_brand_rejects_non_ascii_decimal_digits` |
| BUG-CARD-2 | `card_number("0")` (also `"18"`, `"4012886"`) | invalid: PAN = IIN + individual account number + check digit (ISO/IEC 7812-1:2017 4.1); minimum PAN length 10 digits (2017 Foreword, clause 4), 8 in the 2015 edition | `True` | `test_card_number_rejects_pan_below_minimum_length` |
| BUG-CARD-3 | `card_number("62123456789012345676")` (20 digits; also 32) | invalid: a PAN has "a maximum of 19 digits" (ISO/IEC 7812-1:2015 3.8; kept in the 2017 edition) | `True` | `test_card_number_rejects_pan_above_maximum_length` |

### Open questions
- Minimum PAN length is 8 in ISO/IEC 7812-1:2015 and 10 in the 2017 edition; Luhn-valid 8- and 9-digit strings (`40128886`, `401288881`) are accepted and not asserted either way.
- `jcb` accepts every `35` prefix (`jcb("3527000000000008")` and `jcb("3590000000000000")` are `True`; published range 3528-3589); `discover` accepts every `60` / `64` prefix (`6010...`, `6012...`, `643...`; published 6011, 644-649); `diners` accepts every `30x` (published 300-305, 3095). The docstrings give no ranges and ISO/IEC 7812 does not list them, so these are not asserted and not reported as findings.
- Brand tables also list other lengths (Visa 13 and 19; UnionPay, JCB, Discover, Mir, Diners up to 19) that the library rejects; the docstrings are silent. UnionPay 17-19 is not asserted; for the other brands "one longer" (17) follows the lengths given in the task brief.
- An all-zero number (`0000000000000000`) passes the Luhn check and is accepted; the standard has no rule against it.
- Non-`str` arguments (`int`, `None`) are outside the documented signature and not tested.
