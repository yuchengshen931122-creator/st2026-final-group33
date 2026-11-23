"""Test Domain against its specification (RFC 1034, 1035, 1123, 2782, 3696 and IDNA)."""

# standard
from importlib.resources import files
from string import ascii_letters, ascii_lowercase, digits

# external
from hypothesis import (
    given,
    settings,
    strategies as st,
)
import pytest

# local
from validators import ValidationError, domain

# "example" in Arabic under the Egyptian IDN ccTLD and "test" in Hebrew under the Hebrew
# transliteration of "com"; written as escapes to keep this file left-to-right.
_ARABIC_NAME = "\u0645\u062b\u0627\u0644.\u0645\u0635\u0631"
_HEBREW_NAME = "\u05de\u05d1\u05d7\u05df.\u05e7\u05d5\u05dd"

_LET_DIG = ascii_letters + digits
_NON_LDH_ASCII = sorted(set(map(chr, range(128))) - set(_LET_DIG + "-."))


def _a_label(u_label: str):
    """Encode a U-label into its A-label with the standard Punycode codec (RFC 3492)."""
    return "xn--" + u_label.encode("punycode").decode("ascii")


def _u_label_of_encoded_length(length: int):
    """Build a U-label whose A-label has exactly `length` characters."""
    u_label = "ü" * (length - 6)
    assert len(_a_label(u_label)) == length
    return u_label


def _name_of_longest_labels(last_label_length: int):
    """Build a name of three 63-character labels and a last label of the given length."""
    return ".".join(["a" * 63, "b" * 63, "c" * 63, "d" * last_label_length])


def _idn_of_encoded_length(length: int):
    """Build an IDN under 253 characters whose encoded form has exactly `length` characters."""
    u_label = _u_label_of_encoded_length(63)
    filler = "a" * (length - len("." + ".".join([_a_label(u_label)] * 3) + ".com"))
    name = ".".join([filler] + [u_label] * 3 + ["com"])
    assert len(".".join([filler] + [_a_label(u_label)] * 3 + ["com"])) == length
    assert len(name) < 253
    return name


def _iana_tlds():
    """Read the IANA list shipped with the package; its first line is a comment."""
    lines = files("validators").joinpath("_tld.txt").read_text(encoding="ascii").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


_IANA_TLDS = _iana_tlds()


def _text_of_even_size(alphabet, min_size: int, max_size: int):
    """Generate text whose length is drawn first, so that long values are not rare."""
    return st.integers(min_value=min_size, max_value=max_size).flatmap(
        lambda size: st.text(alphabet, min_size=size, max_size=size)
    )


def _ldh_labels_of_size(size: int):
    """Generate labels of `size` letters, digits and interior hyphens (made frequent)."""
    edge = st.sampled_from(_LET_DIG)
    if size == 1:
        return edge
    interior = st.text(st.sampled_from(_LET_DIG + "-" * 12), min_size=size - 2, max_size=size - 2)
    return st.builds("{}{}{}".format, edge, interior, edge)


# Labels of RFC 1034 section 3.5 as relaxed by RFC 1123 section 2.1, 1 to 63 characters.
# Labels with "--" in the third and fourth position are left out, RFC 5890 section 2.3.1
# reserves them.
_LDH_LABELS = (
    st.integers(min_value=1, max_value=63)
    .flatmap(_ldh_labels_of_size)
    .filter(lambda label: label[2:4] != "--")
)

# Names of one to four such labels under an alphabetic TLD, at most 253 characters long.
_LDH_NAMES = st.builds(
    lambda labels, tld: ".".join([*labels, tld]),
    st.lists(_LDH_LABELS, min_size=1, max_size=4),
    _text_of_even_size(ascii_letters, 2, 63),
).filter(lambda name: len(name) <= 253)

# Lower-case Cyrillic letters and CJK ideographs: no case folding, no normalisation.
_IDN_LETTERS = st.one_of(
    st.characters(min_codepoint=0x0430, max_codepoint=0x044F),
    st.characters(min_codepoint=0x4E00, max_codepoint=0x9FA5),
)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("EXAMPLE.COM", id="DM-EP-02-upper"),
        pytest.param("eXaMpLe.CoM", id="DM-EP-02-mixed"),
        pytest.param("my-example.com", id="DM-EP-03-single"),
        pytest.param("foo--bar.example.com", id="DM-EP-03-run"),
        pytest.param("a-bc.com", id="DM-BV-01-second"),
        pytest.param("ab-c.com", id="DM-BV-01-penultimate"),
        pytest.param("XN--BCHER-KVA.example", id="DM-EP-06-upper-prefix"),
        pytest.param("www.müller.example.com", id="DM-EP-07-middle-label"),
        pytest.param(_ARABIC_NAME, id="DM-EP-08-arabic"),
        pytest.param(_HEBREW_NAME, id="DM-EP-08-hebrew"),
    ],
)
def test_returns_true_on_well_formed_domain(value: str):
    """Test returns true on well formed domain."""
    assert domain(value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("", id="DM-EP-09"),
        pytest.param(".example.com", id="DM-EP-10-leading-dot"),
        pytest.param("example..com", id="DM-EP-10-double-dot"),
        pytest.param("www.-example.com", id="DM-EP-11-middle-leading"),
        pytest.param("www.example-.com", id="DM-EP-11-middle-trailing"),
        pytest.param("-.com", id="DM-EP-11-hyphen-only"),
        pytest.param("example.com-", id="DM-EP-11-tld-trailing"),
        pytest.param("exa_mple.com", id="DM-EP-12-interior"),
        pytest.param("_sip._tcp.example.com", id="DM-EP-12-service"),
        pytest.param("example.com/", id="DM-EP-13-slash"),
        pytest.param("user@example.com", id="DM-EP-13-at"),
        pytest.param("*.example.com", id="DM-EP-13-wildcard"),
        pytest.param("http://example.com", id="DM-EP-13-scheme"),
        pytest.param("example%2Ecom", id="DM-EP-13-percent"),
        pytest.param("example,com", id="DM-EP-13-comma"),
        pytest.param("example\x00.com", id="DM-EP-13-nul"),
        pytest.param("example.com.", id="DM-EP-24"),
    ],
)
def test_returns_failed_validation_on_malformed_domain(value: str):
    """Test returns failed validation on malformed domain."""
    assert isinstance(domain(value), ValidationError)


@pytest.mark.parametrize(
    ("value", "rfc_1034"),
    [
        pytest.param(" ", False, id="DM-EP-14-only-space"),
        pytest.param("exam ple.com", False, id="DM-EP-14-inner-space"),
        pytest.param(" example.com", False, id="DM-EP-14-leading-space"),
        pytest.param("example.com ", False, id="DM-EP-14-trailing-space"),
        pytest.param("example\t.com", False, id="DM-EP-14-tab"),
        pytest.param("example.com\n", False, id="DM-EP-14-trailing-newline"),
        pytest.param("example.com\r\n", False, id="DM-EP-14-trailing-crlf"),
        pytest.param("example.com.\n", True, id="DM-EP-14-newline-after-dot"),
        pytest.param("example.com. ", True, id="DM-EP-14-space-after-dot"),
        pytest.param("exam\u00a0ple.com", False, id="DM-EP-15-no-break-space"),
        pytest.param("exam\u3000ple.com", False, id="DM-EP-15-ideographic-space"),
    ],
)
def test_returns_failed_validation_on_whitespace(value: str, rfc_1034: bool):
    """Test returns failed validation on whitespace."""
    assert isinstance(domain(value, rfc_1034=rfc_1034), ValidationError)


@pytest.mark.parametrize(
    ("value", "rfc_2782"),
    [
        pytest.param("www.a.com", False, id="DM-BV-02-1"),
        pytest.param("www." + "b" * 63 + ".com", False, id="DM-BV-02-63"),
        pytest.param("example." + "a" * 63, False, id="DM-BV-03-63"),
        pytest.param("_" + "a" * 62 + "._tcp.example.com", True, id="DM-BV-04-63"),
        pytest.param(_u_label_of_encoded_length(63) + ".com", False, id="DM-BV-05-63"),
    ],
)
def test_returns_true_on_label_within_length_limit(value: str, rfc_2782: bool):
    """Test returns true on label within length limit."""
    assert domain(value, rfc_2782=rfc_2782)


@pytest.mark.parametrize(
    ("value", "rfc_2782"),
    [
        pytest.param("www." + "b" * 64 + ".com", False, id="DM-BV-02-64"),
        pytest.param("example." + "a" * 64, False, id="DM-BV-03-64"),
        pytest.param("_" + "a" * 63 + "._tcp.example.com", True, id="DM-BV-04-64"),
        pytest.param(_u_label_of_encoded_length(64) + ".com", False, id="DM-BV-05-64"),
    ],
)
def test_returns_failed_validation_on_label_beyond_length_limit(value: str, rfc_2782: bool):
    """Test returns failed validation on label beyond length limit."""
    assert isinstance(domain(value, rfc_2782=rfc_2782), ValidationError)


@pytest.mark.parametrize(
    ("value", "rfc_1034"),
    [
        pytest.param(_name_of_longest_labels(61), False, id="DM-BV-06-253"),
        pytest.param(_name_of_longest_labels(61) + ".", True, id="DM-BV-07-253-and-dot"),
        pytest.param("a." * 125 + "com", False, id="DM-BV-08-126-labels"),
        pytest.param(_idn_of_encoded_length(253), False, id="DM-BV-09-253-encoded"),
    ],
)
def test_returns_true_on_name_within_length_limit(value: str, rfc_1034: bool):
    """Test returns true on name within length limit."""
    assert domain(value, rfc_1034=rfc_1034)


@pytest.mark.parametrize(
    ("value", "rfc_1034"),
    [
        pytest.param(_name_of_longest_labels(62), False, id="DM-BV-06-254"),
        pytest.param(_name_of_longest_labels(62) + ".", True, id="DM-BV-07-254-and-dot"),
        pytest.param("a." * 126 + "ab", False, id="DM-BV-08-127-labels"),
        pytest.param(_idn_of_encoded_length(254), False, id="DM-BV-09-254-encoded"),
    ],
)
def test_returns_failed_validation_on_name_beyond_length_limit(value: str, rfc_1034: bool):
    """Test returns failed validation on name beyond length limit."""
    assert isinstance(domain(value, rfc_1034=rfc_1034), ValidationError)


def test_returns_failed_validation_on_second_trailing_dot():
    """Test returns failed validation on second trailing dot (DM-BV-10)."""
    assert isinstance(domain("example.com..", rfc_1034=True), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("\ufb01sh.com", id="DM-EP-17-ligature"),
        pytest.param("example\u00b2.com", id="DM-EP-17-superscript"),
        pytest.param("exa\ue000mple.com", id="DM-EP-20-private-use"),
        pytest.param("exam\u202eple.com", id="DM-EP-20-right-to-left-override"),
        pytest.param("exa\u200emple.com", id="DM-EP-20-left-to-right-mark"),
        pytest.param("exa\ufffdmple.com", id="DM-EP-20-replacement-character"),
        pytest.param("a\u05d0.com", id="DM-EP-21-ltr-then-rtl"),
        pytest.param("\u05d0a.com", id="DM-EP-21-rtl-then-ltr"),
        pytest.param("ü!.com", id="DM-EP-22-exclamation"),
        pytest.param("büch/er.de", id="DM-EP-22-slash"),
        pytest.param("ü_ü.com", id="DM-EP-22-underscore"),
    ],
)
def test_returns_failed_validation_on_unusable_unicode(value: str):
    """Test returns failed validation on unusable unicode."""
    assert isinstance(domain(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-DOMAIN-1: an IDN label that starts or ends with a hyphen is accepted",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("-bücher.de", id="DM-EP-23-leading"),
        pytest.param("bücher-.de", id="DM-EP-23-trailing"),
        pytest.param("www.-bücher.de", id="DM-EP-23-middle-label"),
        pytest.param("example.ü-", id="DM-EP-23-last-label"),
    ],
)
def test_returns_failed_validation_on_idn_label_with_edge_hyphen(value: str):
    """Test returns failed validation on IDN label with edge hyphen."""
    assert isinstance(domain(value), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("_sip._tcp.example.com", id="DM-EP-25-service-and-protocol"),
        pytest.param("_ldap._tcp.dc._msdcs.example.com", id="DM-EP-25-nested"),
    ],
)
def test_returns_true_on_service_record_name(value: str):
    """Test returns true on service record name."""
    assert domain(value, rfc_2782=True)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("example." + _IANA_TLDS[0].lower(), id="DM-BV-11-first-entry"),
        pytest.param("example." + _IANA_TLDS[-1].lower(), id="DM-BV-11-last-entry"),
        pytest.param("example.COM", id="DM-EP-27-upper"),
        pytest.param("example.Museum", id="DM-EP-27-capitalised"),
        pytest.param("example.XN--P1AI", id="DM-EP-27-upper-a-label"),
        pytest.param("ПРИМЕР.РФ", id="DM-EP-28-upper-cyrillic"),
        pytest.param(_ARABIC_NAME, id="DM-EP-28-arabic"),
        pytest.param("交通大學.台灣", id="DM-EP-28-han"),
    ],
)
def test_returns_true_on_listed_top_level_domain(value: str):
    """Test returns true on listed top level domain."""
    assert domain(value, consider_tld=True)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("example.test", id="DM-EP-29-reserved-test"),
        pytest.param("example.invalid", id="DM-EP-29-reserved-invalid"),
        pytest.param("example.local", id="DM-EP-29-reserved-local"),
        pytest.param("example.museu", id="DM-EP-29-prefix-of-listed"),
        pytest.param("example.oogle", id="DM-EP-29-suffix-of-listed"),
    ],
)
def test_returns_failed_validation_on_unlisted_top_level_domain(value: str):
    """Test returns failed validation on unlisted top level domain."""
    assert isinstance(domain(value, consider_tld=True), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("example.test", id="DM-EP-30-reserved-test"),
        pytest.param("example.invalid", id="DM-EP-30-reserved-invalid"),
    ],
)
def test_returns_true_on_unlisted_top_level_domain_when_not_considered(value: str):
    """Test returns true on unlisted top level domain when not considered."""
    assert domain(value)


@pytest.mark.parametrize(
    ("consider_tld", "rfc_1034", "rfc_2782"),
    [
        pytest.param(False, False, False, id="DM-DT-01"),
        pytest.param(False, False, True, id="DM-DT-02"),
        pytest.param(False, True, False, id="DM-DT-03"),
        pytest.param(False, True, True, id="DM-DT-04"),
        pytest.param(True, False, False, id="DM-DT-05"),
        pytest.param(True, False, True, id="DM-DT-06"),
        pytest.param(True, True, False, id="DM-DT-07"),
        pytest.param(True, True, True, id="DM-DT-08"),
    ],
)
def test_returns_true_on_plain_domain_whatever_the_flags(
    consider_tld: bool, rfc_1034: bool, rfc_2782: bool
):
    """Test returns true on plain domain whatever the flags."""
    assert domain(
        "www.example.org", consider_tld=consider_tld, rfc_1034=rfc_1034, rfc_2782=rfc_2782
    )


@pytest.mark.parametrize(
    ("value", "consider_tld"),
    [
        pytest.param("_sip._tcp.example.com.", False, id="DM-DT-04-listed"),
        pytest.param("_sip._tcp.example.com.", True, id="DM-DT-08-listed"),
        pytest.param("_sip._tcp.example.test.", False, id="DM-DT-04-unlisted"),
    ],
)
def test_returns_true_on_absolute_service_name_when_flags_allow_it(value: str, consider_tld: bool):
    """Test returns true on absolute service name when flags allow it."""
    assert domain(value, consider_tld=consider_tld, rfc_1034=True, rfc_2782=True)


@pytest.mark.parametrize(
    ("value", "consider_tld", "rfc_1034", "rfc_2782"),
    [
        pytest.param("_sip._tcp.example.com.", False, False, False, id="DM-DT-01-listed"),
        pytest.param("_sip._tcp.example.com.", False, False, True, id="DM-DT-02-listed"),
        pytest.param("_sip._tcp.example.com.", False, True, False, id="DM-DT-03-listed"),
        pytest.param("_sip._tcp.example.com.", True, False, False, id="DM-DT-05-listed"),
        pytest.param("_sip._tcp.example.com.", True, False, True, id="DM-DT-06-listed"),
        pytest.param("_sip._tcp.example.com.", True, True, False, id="DM-DT-07-listed"),
        pytest.param("_sip._tcp.example.test.", False, False, False, id="DM-DT-01-unlisted"),
        pytest.param("_sip._tcp.example.test.", False, False, True, id="DM-DT-02-unlisted"),
        pytest.param("_sip._tcp.example.test.", False, True, False, id="DM-DT-03-unlisted"),
        pytest.param("_sip._tcp.example.test.", True, False, False, id="DM-DT-05-unlisted"),
        pytest.param("_sip._tcp.example.test.", True, False, True, id="DM-DT-06-unlisted"),
        pytest.param("_sip._tcp.example.test.", True, True, False, id="DM-DT-07-unlisted"),
        pytest.param("_sip._tcp.example.test.", True, True, True, id="DM-DT-08-unlisted"),
    ],
)
def test_returns_failed_validation_on_absolute_service_name_when_a_flag_forbids_it(
    value: str, consider_tld: bool, rfc_1034: bool, rfc_2782: bool
):
    """Test returns failed validation on absolute service name when a flag forbids it."""
    assert isinstance(
        domain(value, consider_tld=consider_tld, rfc_1034=rfc_1034, rfc_2782=rfc_2782),
        ValidationError,
    )


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("_sip.-tcp.example.com.", id="DM-DT-09-edge-hyphen"),
        pytest.param("_sip._tcp.exa$mple.com.", id="DM-DT-09-punctuation"),
        pytest.param("_sip._tcp.example.com. ", id="DM-DT-09-whitespace"),
        pytest.param("_sip._tcp..example.com.", id="DM-DT-09-empty-label"),
        pytest.param("_sip._tcp.example.123.", id="DM-DT-09-numeric-tld"),
    ],
)
def test_returns_failed_validation_on_other_defects_with_all_flags_set(value: str):
    """Test returns failed validation on other defects with all flags set."""
    assert isinstance(
        domain(value, consider_tld=True, rfc_1034=True, rfc_2782=True), ValidationError
    )


@settings(max_examples=200)
@given(value=_LDH_NAMES)
def test_returns_true_on_any_name_of_the_preferred_syntax(value: str):
    """Test returns true on any name of the preferred syntax (DM-PB-01)."""
    assert domain(value)
    assert domain(value, rfc_1034=True, rfc_2782=True)


@settings(max_examples=200)
@given(value=_LDH_NAMES, char=st.sampled_from(_NON_LDH_ASCII), data=st.data())
def test_returns_failed_validation_on_any_other_ascii_character(
    value: str, char: str, data: st.DataObject
):
    """Test returns failed validation on any other ASCII character (DM-PB-02)."""
    position = data.draw(st.integers(min_value=0, max_value=len(value)))
    spoiled = value[:position] + char + value[position:]
    assert isinstance(domain(spoiled), ValidationError)
    assert isinstance(domain(spoiled, rfc_1034=True), ValidationError)


@settings(max_examples=200)
@given(value=_LDH_NAMES)
def test_trailing_dot_is_accepted_only_once_and_only_with_rfc_1034(value: str):
    """Test trailing dot is accepted only once and only with rfc_1034 (DM-PB-03)."""
    assert domain(value + ".", rfc_1034=True)
    assert isinstance(domain(value + "."), ValidationError)
    assert isinstance(domain(value + "..", rfc_1034=True), ValidationError)


@settings(max_examples=200)
@given(
    size=st.integers(min_value=1, max_value=90),
    before=st.lists(st.text(_LET_DIG, min_size=1, max_size=8), max_size=3),
    after=st.lists(st.text(_LET_DIG, min_size=1, max_size=8), max_size=3),
)
def test_label_is_limited_to_63_octets_wherever_it_stands(
    size: int, before: list[str], after: list[str]
):
    """Test label is limited to 63 octets wherever it stands (DM-PB-04)."""
    result = domain(".".join([*before, "x" * size, *after, "com"]))
    if size <= 63:
        assert result
    else:
        assert isinstance(result, ValidationError)


@settings(max_examples=200)
@given(u_label=_text_of_even_size(_IDN_LETTERS, 1, 40))
def test_u_label_and_its_a_label_get_the_same_verdict(u_label: str):
    """Test U-label and its A-label get the same verdict (DM-PB-05)."""
    a_label = _a_label(u_label)
    for result in (domain(u_label + ".com"), domain(a_label + ".com")):
        if len(a_label) <= 63:
            assert result
        else:
            assert isinstance(result, ValidationError)


@settings(max_examples=200)
@given(
    tld=st.sampled_from(_IANA_TLDS),
    recase=st.sampled_from([str.lower, str.upper, str.capitalize]),
)
def test_returns_true_on_every_listed_top_level_domain_in_any_case(tld: str, recase):
    """Test returns true on every listed top level domain in any case (DM-PB-06)."""
    assert domain("example." + recase(tld), consider_tld=True)


@settings(max_examples=200)
@given(
    # "onion" is a special-use name (RFC 7686) that upstream accepts on purpose
    tld=st.text(ascii_lowercase, min_size=2, max_size=12).filter(
        lambda tld: tld.upper() not in _IANA_TLDS and tld != "onion"
    )
)
def test_returns_failed_validation_on_random_unlisted_top_level_domain(tld: str):
    """Test returns failed validation on random unlisted top level domain (DM-PB-07)."""
    assert domain("example." + tld)
    assert isinstance(domain("example." + tld, consider_tld=True), ValidationError)
