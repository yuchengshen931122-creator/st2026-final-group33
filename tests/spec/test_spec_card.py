"""Specification-based tests for Card.

Designed from the docstrings, ISO/IEC 7812-1 (PAN format, Luhn check digit of Annex B) and
the issuer prefix ranges and lengths of each brand. The ids of the parametrized cases refer to
the equivalence classes (EP), boundary values (BV) and properties (PB) of the test strategy.
"""

# standard
import string

# external
from hypothesis import (
    assume,
    given,
    settings,
    strategies as st,
)
import pytest

# local
from validators import (
    ValidationError,
    amex,
    card_number,
    diners,
    discover,
    jcb,
    mastercard,
    mir,
    unionpay,
    visa,
)

# Digit sum of 2 * d for d = 0..9, the "double-add-double" step of the Luhn formula.
_DOUBLED = "0246813579"

# brand -> (validator, strategy for an issuer prefix, allowed lengths)
_BRANDS = {
    "visa": (visa, st.just(4), (16,)),
    "mastercard": (mastercard, st.integers(51, 55) | st.integers(2221, 2720), (16,)),
    "amex": (amex, st.sampled_from((34, 37)), (15,)),
    "unionpay": (unionpay, st.just(62), (16,)),
    "diners": (diners, st.integers(300, 305) | st.sampled_from((36, 38, 39)), (14, 16)),
    "jcb": (jcb, st.integers(3528, 3589), (16,)),
    "discover": (discover, st.just(6011) | st.integers(644, 649) | st.just(65), (16,)),
    "mir": (mir, st.integers(2200, 2204), (16,)),
}


def _with_check_digit(body: str):
    """Append the Luhn check digit (ISO/IEC 7812-1 Annex B) to a string of digits."""
    total = sum(
        int(_DOUBLED[int(char)]) if index % 2 == 0 else int(char)
        for index, char in enumerate(reversed(body))
    )
    return body + str(-total % 10)


def _in_script(number: str, zero: str):
    """Rewrite ASCII digits with the decimal digits of the script whose zero is given."""
    return "".join(chr(ord(zero) + int(char)) for char in number)


def _digits(min_size: int, max_size: int):
    """Return a strategy for strings of ASCII digits."""
    return st.text(alphabet=string.digits, min_size=min_size, max_size=max_size)


@st.composite
def _pans(draw: st.DrawFn):
    """Draw a Luhn-valid number of 10 to 19 digits."""
    return _with_check_digit(draw(_digits(9, 18)))


@st.composite
def _brand_numbers(draw: st.DrawFn, brand: str):
    """Draw a Luhn-valid number with an issuer prefix and a length of the given brand."""
    _, prefixes, lengths = _BRANDS[brand]
    prefix = str(draw(prefixes))
    size = draw(st.sampled_from(lengths)) - len(prefix) - 1
    return _with_check_digit(prefix + draw(_digits(size, size)))


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("4539578763621486", id="CD-EP-01"),
        pytest.param("0123456789012347", id="CD-EP-02"),
        pytest.param("5105105105105100", id="CD-EP-03"),
        pytest.param("4012888881", id="CD-BV-01-in-10"),
        pytest.param("6212345678901234569", id="CD-BV-02-in-19"),
    ],
)
def test_card_number_accepts_well_formed_pan(value: str):
    """Test card_number accepts ASCII digit strings of legal length with a correct check digit."""
    assert card_number(value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("", id="CD-EP-04-empty"),
        pytest.param(" ", id="CD-EP-04-blank"),
        pytest.param("4539578763a21486", id="CD-EP-05-letter"),
        pytest.param("51O51O51O51O51OO", id="CD-EP-05-letter-o-for-zero"),
        pytest.param("4539 5787 6362 1486", id="CD-EP-06"),
        pytest.param("4539-5787-6362-1486", id="CD-EP-07"),
        pytest.param(" 4539578763621486", id="CD-EP-08-leading-space"),
        pytest.param("4539578763621486 ", id="CD-EP-08-trailing-space"),
        pytest.param("4539578763621486\n", id="CD-EP-08-trailing-newline"),
        pytest.param("+4539578763621486", id="CD-EP-09-plus"),
        pytest.param("-4539578763621486", id="CD-EP-09-minus"),
        pytest.param("4539578763621486.0", id="CD-EP-09-point"),
        pytest.param("45395787636²1486", id="CD-EP-11-superscript-two"),
        pytest.param("④539578763621486", id="CD-EP-11-circled-four"),
    ],
)
def test_card_number_rejects_characters_other_than_digits(value: str):
    """Test card_number rejects empty strings, letters, separators, signs and numerals."""
    assert isinstance(card_number(value), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("4539578763621487", id="CD-EP-12-plus-one"),
        pytest.param("4539578763621485", id="CD-EP-12-minus-one"),
        pytest.param("4539578163621486", id="CD-EP-13"),
        pytest.param("4593578763621486", id="CD-EP-14-body"),
        pytest.param("4539578763621468", id="CD-EP-14-check-digit"),
        pytest.param("5105105105105101", id="CD-BV-03-out-1"),
        pytest.param("5105105105105109", id="CD-BV-03-out-9"),
    ],
)
def test_card_number_rejects_luhn_errors(value: str):
    """Test card_number rejects a wrong, substituted or transposed digit."""
    assert isinstance(card_number(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-CARD-1: non-ASCII Unicode decimal digits are accepted as digits of a PAN",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param(_in_script("4539578763621486", "０"), id="CD-EP-10-fullwidth"),
        pytest.param(_in_script("4539578763621486", "٠"), id="CD-EP-10-arabic-indic"),
        pytest.param("453957876362148６", id="CD-EP-10-mixed"),
    ],
)
def test_card_number_rejects_non_ascii_decimal_digits(value: str):
    """Test card_number rejects fullwidth and Arabic-Indic digits."""
    assert isinstance(card_number(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-CARD-1: non-ASCII Unicode decimal digits are accepted as digits of a PAN",
)
@pytest.mark.parametrize(
    ("validate", "value"),
    [
        pytest.param(visa, "4" + _in_script("000000000000002", "０"), id="CD-EP-10-visa"),
        pytest.param(amex, "37" + _in_script("0000000000002", "٠"), id="CD-EP-10-amex"),
        pytest.param(mir, "2200" + _in_script("000000000004", "０"), id="CD-EP-10-mir"),
    ],
)
def test_brand_rejects_non_ascii_decimal_digits(validate, value: str):
    """Test brand validators reject non-ASCII digits after an ASCII issuer prefix."""
    assert isinstance(validate(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-CARD-2: Luhn-valid strings below the minimum PAN length are accepted",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("0", id="CD-EP-15-1"),
        pytest.param("18", id="CD-EP-15-2"),
        pytest.param("4012886", id="CD-BV-01-out-7"),
    ],
)
def test_card_number_rejects_pan_below_minimum_length(value: str):
    """Test card_number rejects Luhn-valid strings of fewer than 8 digits."""
    assert isinstance(card_number(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-CARD-3: Luhn-valid strings of more than 19 digits are accepted",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("62123456789012345676", id="CD-BV-02-out-20"),
        pytest.param("40128888888818814012888888881881", id="CD-EP-16"),
    ],
)
def test_card_number_rejects_pan_above_maximum_length(value: str):
    """Test card_number rejects Luhn-valid strings of more than 19 digits."""
    assert isinstance(card_number(value), ValidationError)


@pytest.mark.parametrize(
    ("validate", "value"),
    [
        pytest.param(visa, "4000000000000002", id="CD-BV-04-in-4000"),
        pytest.param(visa, "4999999999999996", id="CD-BV-04-in-4999"),
        pytest.param(mastercard, "5100000000000008", id="CD-BV-06-in-51"),
        pytest.param(mastercard, "5500000000000004", id="CD-BV-06-in-55"),
        pytest.param(mastercard, "2221000000000009", id="CD-BV-07-in-2221"),
        pytest.param(mastercard, "2720000000000005", id="CD-BV-07-in-2720"),
        pytest.param(mastercard, "5300000000000006", id="CD-EP-20-53"),
        pytest.param(mastercard, "2229000000000001", id="CD-EP-20-2229"),
        pytest.param(mastercard, "2230000000000008", id="CD-EP-20-2230"),
        pytest.param(mastercard, "2299000000000006", id="CD-EP-20-2299"),
        pytest.param(mastercard, "2300000000000003", id="CD-EP-20-2300"),
        pytest.param(mastercard, "2500000000000001", id="CD-EP-20-2500"),
        pytest.param(mastercard, "2699000000000002", id="CD-EP-20-2699"),
        pytest.param(mastercard, "2700000000000009", id="CD-EP-20-2700"),
        pytest.param(mastercard, "2719000000000008", id="CD-EP-20-2719"),
        pytest.param(amex, "340000000000009", id="CD-BV-09-in-34"),
        pytest.param(diners, "30000000000004", id="CD-EP-22-30x14"),
        pytest.param(diners, "3600000000000008", id="CD-EP-22-36x16"),
        pytest.param(diners, "38000000000006", id="CD-EP-22-38x14"),
        pytest.param(diners, "3800000000000006", id="CD-EP-22-38x16"),
        pytest.param(diners, "39000000000005", id="CD-EP-22-39x14"),
        pytest.param(diners, "3900000000000005", id="CD-EP-22-39x16"),
        pytest.param(jcb, "3528000000000007", id="CD-BV-18-in-3528"),
        pytest.param(jcb, "3589000000000003", id="CD-BV-18-in-3589"),
        pytest.param(discover, "6440000000000005", id="CD-BV-20-in-644"),
        pytest.param(discover, "6490000000000004", id="CD-BV-20-in-649"),
        pytest.param(discover, "6500000000000002", id="CD-BV-21-in-650"),
        pytest.param(discover, "6590000000000003", id="CD-BV-21-in-659"),
        pytest.param(mir, "2202000000000002", id="CD-EP-23"),
    ],
)
def test_brand_accepts_prefix_inside_issuer_range(validate, value: str):
    """Test brand validators accept the first, last and interior prefixes of their ranges."""
    assert validate(value)


@pytest.mark.parametrize(
    ("validate", "value"),
    [
        pytest.param(visa, "3999999999999998", id="CD-BV-04-out-3999"),
        pytest.param(visa, "5000000000000009", id="CD-BV-04-out-5000"),
        pytest.param(visa, "2200123456789019", id="CD-EP-25"),
        pytest.param(mastercard, "5000000000000009", id="CD-BV-06-out-50"),
        pytest.param(mastercard, "5600000000000003", id="CD-BV-06-out-56"),
        pytest.param(mastercard, "2220000000000000", id="CD-BV-07-out-2220"),
        pytest.param(mastercard, "2721000000000004", id="CD-BV-07-out-2721"),
        pytest.param(mastercard, "2800000000000008", id="CD-EP-21"),
        pytest.param(amex, "330000000000001", id="CD-BV-09-out-33"),
        pytest.param(amex, "350000000000006", id="CD-BV-09-out-35"),
        pytest.param(amex, "360000000000004", id="CD-BV-10-out-36"),
        pytest.param(amex, "380000000000000", id="CD-BV-10-out-38"),
        pytest.param(unionpay, "6100000000000006", id="CD-BV-12-out-61"),
        pytest.param(unionpay, "6300000000000004", id="CD-BV-12-out-63"),
        pytest.param(diners, "29000000000007", id="CD-BV-14-out-29"),
        pytest.param(diners, "3100000000000003", id="CD-BV-14-out-31"),
        pytest.param(diners, "35000000000009", id="CD-BV-15-out-35"),
        pytest.param(diners, "37000000000007", id="CD-BV-15-out-37"),
        pytest.param(diners, "3700000000000007", id="CD-BV-16-out-37"),
        pytest.param(diners, "40000000000002", id="CD-BV-16-out-40"),
        pytest.param(jcb, "3400000000000000", id="CD-BV-18-out-34"),
        pytest.param(jcb, "3600000000000008", id="CD-BV-18-out-36"),
        pytest.param(discover, "6300000000000004", id="CD-BV-20-out-63"),
        pytest.param(discover, "6600000000000001", id="CD-BV-21-out-66"),
        pytest.param(discover, "5900000000000000", id="CD-BV-22-out-59"),
        pytest.param(discover, "6100000000000006", id="CD-BV-22-out-61"),
        pytest.param(mir, "2199000000000007", id="CD-BV-24-out-2199"),
        pytest.param(mir, "2205000000000009", id="CD-BV-24-out-2205"),
    ],
)
def test_brand_rejects_prefix_outside_issuer_range(validate, value: str):
    """Test brand validators reject Luhn-valid numbers whose prefix is next to their range."""
    assert isinstance(validate(value), ValidationError)


@pytest.mark.parametrize(
    ("validate", "value"),
    [
        pytest.param(visa, "400000000000006", id="CD-BV-05-out-15"),
        pytest.param(visa, "40000000000000006", id="CD-BV-05-out-17"),
        pytest.param(mastercard, "510000000000003", id="CD-BV-08-out-15"),
        pytest.param(mastercard, "27200000000000001", id="CD-BV-08-out-17"),
        pytest.param(amex, "34000000000000", id="CD-BV-11-out-14"),
        pytest.param(amex, "3700000000000007", id="CD-BV-11-out-16"),
        pytest.param(unionpay, "620000000000000", id="CD-BV-13-out-15"),
        pytest.param(diners, "3600000000004", id="CD-BV-17-out-13"),
        pytest.param(diners, "360000000000004", id="CD-BV-17-out-15"),
        pytest.param(diners, "36000000000000004", id="CD-BV-17-out-17"),
        pytest.param(jcb, "352800000000007", id="CD-BV-19-out-15"),
        pytest.param(jcb, "35280000000000007", id="CD-BV-19-out-17"),
        pytest.param(discover, "601100000000001", id="CD-BV-23-out-15"),
        pytest.param(discover, "65000000000000003", id="CD-BV-23-out-17"),
        pytest.param(mir, "220000000000004", id="CD-BV-25-out-15"),
        pytest.param(mir, "22000000000000004", id="CD-BV-25-out-17"),
    ],
)
def test_brand_rejects_length_next_to_brand_length(validate, value: str):
    """Test brand validators reject Luhn-valid numbers one digit shorter or longer."""
    assert isinstance(validate(value), ValidationError)


@pytest.mark.parametrize(
    ("validate", "value"),
    [
        pytest.param(visa, "4000000000000003", id="CD-EP-24-visa"),
        pytest.param(mastercard, "5100000000000009", id="CD-EP-24-mastercard"),
        pytest.param(amex, "340000000000008", id="CD-EP-24-amex"),
        pytest.param(unionpay, "6200000000000006", id="CD-EP-24-unionpay"),
        pytest.param(diners, "36000000000009", id="CD-EP-24-diners"),
        pytest.param(jcb, "3528000000000008", id="CD-EP-24-jcb"),
        pytest.param(discover, "6011000000000005", id="CD-EP-24-discover"),
        pytest.param(mir, "2200000000000005", id="CD-EP-24-mir"),
    ],
)
def test_brand_rejects_wrong_check_digit(validate, value: str):
    """Test brand validators reject their own prefix and length with a wrong check digit."""
    assert isinstance(validate(value), ValidationError)


@settings(max_examples=200)
@given(number=_pans())
def test_card_number_accepts_generated_check_digit(number: str):
    """Property CD-PB-01: a body followed by its Luhn check digit is a valid card number."""
    assert card_number(number)


@settings(max_examples=200)
@given(number=_pans(), shift=st.integers(1, 9))
def test_card_number_rejects_any_other_check_digit(number: str, shift: int):
    """Property CD-PB-02: each of the nine other check digits makes the number invalid."""
    wrong = str((int(number[-1]) + shift) % 10)
    assert isinstance(card_number(number[:-1] + wrong), ValidationError)


@settings(max_examples=200)
@given(number=_pans(), shift=st.integers(1, 9), data=st.data())
def test_card_number_rejects_single_digit_substitution(
    number: str, shift: int, data: st.DataObject
):
    """Property CD-PB-03: replacing any one digit by another digit is detected."""
    index = data.draw(st.integers(0, len(number) - 1))
    wrong = str((int(number[index]) + shift) % 10)
    value = number[:index] + wrong + number[index + 1 :]
    assert isinstance(card_number(value), ValidationError)


@settings(max_examples=200)
@given(number=_pans(), data=st.data())
def test_card_number_rejects_adjacent_transposition(number: str, data: st.DataObject):
    """Property CD-PB-04: swapping two adjacent digits is detected, except 0 with 9."""
    index = data.draw(st.integers(0, len(number) - 2))
    left, right = number[index], number[index + 1]
    assume(left != right and {left, right} != {"0", "9"})
    value = number[:index] + right + left + number[index + 2 :]
    assert isinstance(card_number(value), ValidationError)


@pytest.mark.parametrize("brand", [pytest.param(name, id=f"CD-PB-05-{name}") for name in _BRANDS])
@settings(max_examples=200)
@given(data=st.data())
def test_brand_accepts_generated_number(brand: str, data: st.DataObject):
    """Property CD-PB-05: a valid number with a brand's prefix and length is accepted."""
    number = data.draw(_brand_numbers(brand))
    assert card_number(number)
    assert _BRANDS[brand][0](number)


@settings(max_examples=200)
@given(data=st.data())
def test_generated_brand_number_is_accepted_by_one_brand_only(data: st.DataObject):
    """Property CD-PB-06: a brand's number is rejected by every other brand validator."""
    brand = data.draw(st.sampled_from(sorted(_BRANDS)))
    number = data.draw(_brand_numbers(brand))
    assert [name for name, spec in _BRANDS.items() if spec[0](number)] == [brand]


@settings(max_examples=200)
@given(
    number=_pans(),
    char=st.sampled_from(string.ascii_letters + string.punctuation + " "),
    data=st.data(),
)
def test_card_number_rejects_inserted_non_digit(number: str, char: str, data: st.DataObject):
    """Property CD-PB-07: a printable ASCII non-digit at any position is rejected."""
    index = data.draw(st.integers(0, len(number)))
    value = number[:index] + char + number[index:]
    assert isinstance(card_number(value), ValidationError)
