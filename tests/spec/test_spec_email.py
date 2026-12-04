"""Specification-based tests for eMail.

Designed from the docstring of `validators.email`, RFC 5321 (4.1.2, 4.1.3, 4.5.3.1),
RFC 5322 (3.2.3, 3.2.4, 3.4.1) and RFC 1034/1035. Every parameter id refers to an
equivalence class (EP), boundary value (BV) or decision table row (DT) in
`docs/strategy/email.md`; `BUG-EMAIL-<n>` refers to its "Findings" table.
"""

# standard
import ipaddress
import string

# external
from hypothesis import (
    given,
    settings,
    strategies as st,
)
import pytest

# local
from validators import ValidationError, email

# RFC 5322 3.2.3: the printable characters an atom may hold besides letters and digits
ATEXT_SPECIALS = "!#$%&'*+-/=?^_`{|}~"
ATEXT = string.ascii_letters + string.digits + ATEXT_SPECIALS
# RFC 5322 3.2.3 "specials" that must not appear outside a quoted-string; `@` and `.`
# have their own classes and `;` is already an upstream case
UNQUOTED_SPECIALS = '()<>[]:\\,"'
# C0 controls, space and DEL: never part of an unquoted mailbox (RFC 5321 4.1.2)
CONTROLS_AND_SPACE = [chr(code) for code in range(0x21)] + ["\x7f"]


def _name_of_length(length: int):
    """Build a dotted name of exactly `length` (194 to 255) characters with legal labels."""
    name = ".".join(["a" * 63] * 3 + ["b" * (length - 192)])
    assert len(name) == length
    return name


@st.composite
def _dot_atoms(draw: st.DrawFn):
    """Draw an RFC 5322 dot-atom of 1 to 131 characters, on both sides of the 64 limit."""
    sizes = draw(st.lists(st.integers(min_value=1, max_value=32), min_size=1, max_size=4))
    atoms = [draw(st.text(alphabet=ATEXT, min_size=size, max_size=size)) for size in sizes]
    return ".".join(atoms)


# --- local part: equivalence classes -------------------------------------------------


@pytest.mark.parametrize(
    "char", [pytest.param(char, id=f"EM-EP-03-x{ord(char):02X}") for char in ATEXT_SPECIALS]
)
def test_returns_true_on_atext_special_in_local_part(char: str):
    """Test returns true on each atext special character in the local part."""
    assert email(f"a{char}b@example.com")


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("12345@example.com", id="EM-EP-02"),
        pytest.param("a.b.c.d@example.com", id="EM-EP-04"),
        pytest.param("USER@EXAMPLE.COM", id="EM-EP-05a"),
        pytest.param("User.Name@Example.Com", id="EM-EP-05b"),
        pytest.param('"john..doe"@example.com', id="EM-EP-06a"),
        pytest.param('"a(b)c,d:e;f<g>h[i]"@example.com', id="EM-EP-06b"),
        pytest.param("user@xn--fsqu00a.xn--0zwm56d", id="EM-EP-18"),
    ],
)
def test_returns_true_on_valid_email(value: str):
    """Test returns true on valid email."""
    assert email(value)


@pytest.mark.parametrize(
    "char", [pytest.param(char, id=f"EM-EP-11-x{ord(char):02X}") for char in UNQUOTED_SPECIALS]
)
def test_returns_failed_validation_on_special_in_unquoted_local_part(char: str):
    """Test returns failed validation on an RFC 5322 special outside a quoted-string."""
    assert isinstance(email(f"a{char}b@example.com"), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        # a dot only separates two atoms
        pytest.param(".user@example.com", id="EM-EP-10a"),
        pytest.param("user.@example.com", id="EM-EP-10b"),
        pytest.param("us..er@example.com", id="EM-EP-10c"),
        # control characters are not atext
        pytest.param("us\ter@example.com", id="EM-EP-12a"),
        pytest.param("us\x00er@example.com", id="EM-EP-12b"),
        pytest.param("us\x7fer@example.com", id="EM-EP-12c"),
        # a quoted-string is the whole local part, delimited by exactly two quotes
        pytest.param('"user@example.com', id="EM-EP-13a"),
        pytest.param('user"@example.com', id="EM-EP-13b"),
        pytest.param('"us"er"@example.com', id="EM-EP-13c"),
        pytest.param('"user"name@example.com', id="EM-EP-13d"),
        pytest.param('"user\\"@example.com', id="EM-EP-13e"),
        pytest.param('"us\ner"@example.com', id="EM-EP-13f"),
        pytest.param('"us\x00er"@example.com', id="EM-EP-13g"),
    ],
)
def test_returns_failed_validation_on_invalid_local_part(value: str):
    """Test returns failed validation on invalid local part."""
    assert isinstance(email(value), ValidationError)


# --- whole address and domain part: equivalence classes -------------------------------


@pytest.mark.parametrize(
    "value",
    [
        # more than one unquoted at-sign
        pytest.param("user@name@example.com", id="EM-EP-15a"),
        pytest.param("user@example.com@", id="EM-EP-15b"),
        # other address syntaxes are not an addr-spec
        pytest.param("User Name <user@example.com>", id="EM-EP-16a"),
        pytest.param("<user@example.com>", id="EM-EP-16b"),
        pytest.param("mailto:user@example.com", id="EM-EP-16c"),
        # whitespace around or inside the address
        pytest.param(" user@example.com", id="EM-EP-17a"),
        pytest.param("user@example.com ", id="EM-EP-17b"),
        pytest.param("user@ example.com", id="EM-EP-17c"),
        pytest.param("user@exam ple.com", id="EM-EP-17d"),
        pytest.param("user@example.com\n", id="EM-EP-17e"),
        pytest.param("user@example.com\r\n", id="EM-EP-17f"),
    ],
)
def test_returns_failed_validation_on_invalid_address_structure(value: str):
    """Test returns failed validation on invalid address structure."""
    assert isinstance(email(value), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("user@example..com", id="EM-EP-19a"),
        pytest.param("user@exa_mple.com", id="EM-EP-19b"),
        pytest.param("user@exam!ple.com", id="EM-EP-19c"),
        pytest.param("user@example.123", id="EM-EP-19d"),
        pytest.param("user@example.com:25", id="EM-EP-19e"),
    ],
)
def test_returns_failed_validation_on_invalid_domain_part(value: str):
    """Test returns failed validation on invalid domain part."""
    assert isinstance(email(value), ValidationError)


# --- boundary values -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "flags"),
    [
        # local part: 1 to 64 octets (RFC 5321 4.1.2 and 4.5.3.1.1)
        pytest.param("a@example.com", {}, id="EM-BV-01a"),
        pytest.param("a" * 63 + "@example.com", {}, id="EM-BV-02a"),
        pytest.param("a" * 64 + "@example.com", {}, id="EM-BV-02b"),
        pytest.param('"' + "a" * 62 + '"@example.com', {}, id="EM-BV-03a"),
        # a quoted-string may be empty: DQUOTE *QcontentSMTP DQUOTE
        pytest.param('""@example.com', {}, id="EM-BV-04"),
        # domain name: at most 253 characters, labels at most 63 (RFC 1035 2.3.4)
        pytest.param("user@" + _name_of_length(252), {}, id="EM-BV-05a"),
        pytest.param("user@" + _name_of_length(253), {}, id="EM-BV-05b"),
        pytest.param("user@" + _name_of_length(252) + ".", {"rfc_1034": True}, id="EM-BV-06a"),
        pytest.param("user@" + "a" * 63 + ".com", {}, id="EM-BV-07a"),
        pytest.param("user@a", {"simple_host": True}, id="EM-BV-08a"),
    ],
)
def test_returns_true_on_length_within_limit(value: str, flags: dict[str, bool]):
    """Test returns true on lengths on or just inside an RFC limit."""
    assert email(value, **flags)


@pytest.mark.parametrize(
    ("value", "flags"),
    [
        pytest.param("@example.com", {}, id="EM-BV-01b"),
        pytest.param("a" * 65 + "@example.com", {}, id="EM-BV-02c"),
        pytest.param('"' + "a" * 63 + '"@example.com', {}, id="EM-BV-03b"),
        pytest.param("user@" + _name_of_length(254), {}, id="EM-BV-05c"),
        pytest.param("user@" + _name_of_length(254) + ".", {"rfc_1034": True}, id="EM-BV-06c"),
        pytest.param("user@" + "a" * 64 + ".com", {}, id="EM-BV-07b"),
        pytest.param("user@" + "a" * 64, {"simple_host": True}, id="EM-BV-08c"),
    ],
)
def test_returns_failed_validation_on_length_beyond_limit(value: str, flags: dict[str, bool]):
    """Test returns failed validation on lengths just outside an RFC limit."""
    assert isinstance(email(value, **flags), ValidationError)


# --- flag interactions (decision table) ------------------------------------------------


@pytest.mark.parametrize(
    ("value", "flags"),
    [
        pytest.param("user@example.com", {"simple_host": True}, id="EM-DT-01-simple"),
        pytest.param("user@example.com", {"rfc_1034": True}, id="EM-DT-01-1034"),
        pytest.param("user@example.com", {"rfc_2782": True}, id="EM-DT-01-2782"),
        pytest.param("user@localhost", {"simple_host": True}, id="EM-DT-02-simple"),
        pytest.param("user@example.com.", {"rfc_1034": True}, id="EM-DT-03-1034"),
        pytest.param(
            "user@localhost.", {"simple_host": True, "rfc_1034": True}, id="EM-DT-04-simple+1034"
        ),
        pytest.param("user@_sip._tcp.example.com", {"rfc_2782": True}, id="EM-DT-05-2782"),
        pytest.param(
            "user@_sip._tcp.example.com.",
            {"rfc_1034": True, "rfc_2782": True},
            id="EM-DT-06-1034+2782",
        ),
        # EM-EP-20 (well-formed IPv4 literal with `ipv4_address`) is tested by this case
        pytest.param("user@[192.0.2.1]", {"ipv4_address": True}, id="EM-DT-07-ipv4"),
        pytest.param(
            "user@[192.0.2.1]",
            {"ipv4_address": True, "ipv6_address": True},
            id="EM-DT-07-ipv4+ipv6",
        ),
    ],
)
def test_returns_true_on_domain_form_enabled_by_flags(value: str, flags: dict[str, bool]):
    """Test returns true when the flags allow the form of the domain part."""
    assert email(value, **flags)


@pytest.mark.parametrize(
    ("value", "flags"),
    [
        pytest.param("user@localhost", {"rfc_1034": True}, id="EM-DT-02-1034"),
        pytest.param("user@localhost", {"rfc_2782": True}, id="EM-DT-02-2782"),
        pytest.param("user@example.com.", {}, id="EM-DT-03-none"),
        pytest.param("user@example.com.", {"rfc_2782": True}, id="EM-DT-03-2782"),
        pytest.param("user@localhost.", {"simple_host": True}, id="EM-DT-04-simple"),
        pytest.param("user@localhost.", {"rfc_1034": True}, id="EM-DT-04-1034"),
        pytest.param("user@_sip._tcp.example.com", {}, id="EM-DT-05-none"),
        pytest.param("user@_sip._tcp.example.com", {"rfc_1034": True}, id="EM-DT-05-1034"),
        pytest.param("user@_sip._tcp.example.com.", {"rfc_1034": True}, id="EM-DT-06-1034"),
        pytest.param("user@_sip._tcp.example.com.", {"rfc_2782": True}, id="EM-DT-06-2782"),
        pytest.param("user@[192.0.2.1]", {}, id="EM-DT-07-none"),
        pytest.param("user@[192.0.2.1]", {"ipv6_address": True}, id="EM-DT-07-ipv6"),
        pytest.param(
            "user@[192.0.2.1]",
            {"simple_host": True, "rfc_1034": True, "rfc_2782": True},
            id="EM-DT-07-simple+1034+2782",
        ),
        pytest.param("user@[2001:db8::1]", {}, id="EM-DT-08-none"),
        pytest.param("user@[2001:db8::1]", {"ipv4_address": True}, id="EM-DT-08-ipv4"),
        pytest.param("user@192.0.2.1", {"simple_host": True}, id="EM-DT-09-simple"),
        pytest.param("user@192.0.2.1", {"ipv4_address": True}, id="EM-DT-09-ipv4"),
        pytest.param("user@2001:db8::1", {}, id="EM-DT-10-none"),
        pytest.param("user@2001:db8::1", {"ipv6_address": True}, id="EM-DT-10-ipv6"),
    ],
)
def test_returns_failed_validation_on_domain_form_not_enabled_by_flags(
    value: str, flags: dict[str, bool]
):
    """Test returns failed validation when the flags do not allow the form of the domain part."""
    assert isinstance(email(value, **flags), ValidationError)


# --- address literals (RFC 5321 4.1.3) -------------------------------------------------


@pytest.mark.parametrize(
    ("value", "flags"),
    [
        pytest.param("user@[0.0.0.0]", {"ipv4_address": True}, id="EM-BV-09a"),
        pytest.param("user@[255.255.255.255]", {"ipv4_address": True}, id="EM-BV-09b"),
    ],
)
def test_returns_true_on_address_literal(value: str, flags: dict[str, bool]):
    """Test returns true on a well-formed address literal."""
    assert email(value, **flags)


@pytest.mark.parametrize(
    ("value", "flags"),
    [
        pytest.param("user@[192.0.2]", {"ipv4_address": True}, id="EM-EP-23a"),
        pytest.param("user@[192.0.2.1.1]", {"ipv4_address": True}, id="EM-EP-23b"),
        pytest.param("user@[192.0.2.1/24]", {"ipv4_address": True}, id="EM-EP-23c"),
        pytest.param("user@[2001:db8::g]", {"ipv6_address": True}, id="EM-EP-24a"),
        pytest.param("user@[2001::db8::1]", {"ipv6_address": True}, id="EM-EP-24b"),
        pytest.param("user@[192.0.2.1", {"ipv4_address": True}, id="EM-EP-25a"),
        pytest.param("user@192.0.2.1]", {"ipv4_address": True}, id="EM-EP-25b"),
        pytest.param("user@[]", {"ipv4_address": True}, id="EM-EP-25c"),
        pytest.param("user@[256.255.255.255]", {"ipv4_address": True}, id="EM-BV-09c"),
        pytest.param("user@[1:2:3:4:5:6:7:8:9]", {"ipv6_address": True}, id="EM-BV-10b"),
        pytest.param("user@[1:2:3:4:5:6:7]", {"ipv6_address": True}, id="EM-BV-10c"),
    ],
)
def test_returns_failed_validation_on_malformed_address_literal(value: str, flags: dict[str, bool]):
    """Test returns failed validation on a malformed address literal."""
    assert isinstance(email(value, **flags), ValidationError)


# --- findings: the specification and the implementation disagree -----------------------


@pytest.mark.xfail(
    strict=True, reason="BUG-EMAIL-1: quoted-pair is rejected unless it escapes HTAB or a dot"
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param('"a\\"b"@example.com', id="EM-EP-09a"),
        pytest.param('"a\\\\b"@example.com', id="EM-EP-09b"),
        pytest.param('"a\\ b"@example.com', id="EM-EP-09c"),
        pytest.param('"a\\bc"@example.com', id="EM-EP-09d"),
    ],
)
def test_returns_true_on_quoted_pair_in_quoted_string(value: str):
    """Test returns true on a backslash-escaped character inside a quoted-string."""
    assert email(value)


@pytest.mark.xfail(strict=True, reason="BUG-EMAIL-2: space inside a quoted-string is rejected")
@pytest.mark.parametrize(
    "value",
    [
        pytest.param('"john smith"@example.com', id="EM-EP-07a"),
        pytest.param('" "@example.com', id="EM-EP-07b"),
    ],
)
def test_returns_true_on_space_in_quoted_string(value: str):
    """Test returns true on a space inside a quoted-string."""
    assert email(value)


@pytest.mark.xfail(strict=True, reason="BUG-EMAIL-3: at-sign inside a quoted-string is rejected")
@pytest.mark.parametrize("value", [pytest.param('"a@b"@example.com', id="EM-EP-08")])
def test_returns_true_on_at_sign_in_quoted_string(value: str):
    """Test returns true on an at-sign inside a quoted-string."""
    assert email(value)


@pytest.mark.xfail(
    strict=True, reason="BUG-EMAIL-4: RFC 5321 IPv6 literal with its 'IPv6:' tag is rejected"
)
@pytest.mark.parametrize(
    ("value", "flags"),
    [
        pytest.param("user@[IPv6:2001:db8::1]", {"ipv6_address": True}, id="EM-DT-08-ipv6"),
        pytest.param(
            "user@[IPv6:2001:db8::1]",
            {"ipv4_address": True, "ipv6_address": True},
            id="EM-DT-08-ipv4+ipv6",
        ),
        pytest.param(
            "user@[IPv6:2001:0db8:0000:0000:0000:0000:0000:0001]",
            {"ipv6_address": True},
            id="EM-EP-21a",
        ),
        pytest.param("user@[IPv6:2001:DB8::1]", {"ipv6_address": True}, id="EM-EP-21b"),
        pytest.param("user@[IPv6:::ffff:192.0.2.1]", {"ipv6_address": True}, id="EM-EP-21c"),
        pytest.param("user@[IPv6:2001:db8::1]", {"ipv6_address": True}, id="EM-EP-22a"),
        pytest.param("user@[IPv6:::1]", {"ipv6_address": True}, id="EM-EP-22b"),
        pytest.param("user@[IPv6:1:2:3:4:5:6:7:8]", {"ipv6_address": True}, id="EM-BV-10a"),
    ],
)
def test_returns_true_on_tagged_ipv6_address_literal(value: str, flags: dict[str, bool]):
    """Test returns true on an IPv6 address literal written as RFC 5321 requires."""
    assert email(value, **flags)


@pytest.mark.xfail(
    strict=True, reason="BUG-EMAIL-5: repeated brackets around an address literal are accepted"
)
@pytest.mark.parametrize(
    ("value", "flags"),
    [
        pytest.param("user@[[192.0.2.1]]", {"ipv4_address": True}, id="EM-EP-26a"),
        pytest.param("user@[192.0.2.1]]", {"ipv4_address": True}, id="EM-EP-26b"),
    ],
)
def test_returns_failed_validation_on_repeated_brackets(value: str, flags: dict[str, bool]):
    """Test returns failed validation on more than one pair of brackets."""
    assert isinstance(email(value, **flags), ValidationError)


@pytest.mark.xfail(
    strict=True, reason="BUG-EMAIL-6: a bracketed host name is accepted as an address literal"
)
@pytest.mark.parametrize(
    ("value", "flags"),
    [
        pytest.param("user@[example.com]", {"ipv4_address": True}, id="EM-EP-27a"),
        pytest.param(
            "user@[localhost]", {"ipv4_address": True, "simple_host": True}, id="EM-EP-27b"
        ),
    ],
)
def test_returns_failed_validation_on_bracketed_host_name(value: str, flags: dict[str, bool]):
    """Test returns failed validation on brackets that do not hold an IP address."""
    assert isinstance(email(value, **flags), ValidationError)


@pytest.mark.xfail(
    strict=True, reason="BUG-EMAIL-7: 253-character name plus root dot is rejected with rfc_1034"
)
@pytest.mark.parametrize(
    "value", [pytest.param("user@" + _name_of_length(253) + ".", id="EM-BV-06b")]
)
def test_returns_true_on_longest_name_with_trailing_dot(value: str):
    """Test returns true on a 253-character domain name followed by the root dot."""
    assert email(value, rfc_1034=True)


@pytest.mark.xfail(
    strict=True, reason="BUG-EMAIL-8: single-label host of 62 or 63 characters is rejected"
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("user@" + "a" * 62, id="EM-BV-08-inside-62"),
        pytest.param("user@" + "a" * 63, id="EM-BV-08b"),
    ],
)
def test_returns_true_on_longest_simple_host_label(value: str):
    """Test returns true on a simple host name of 63 characters."""
    assert email(value, simple_host=True)


# --- property-based tests --------------------------------------------------------------


# EM-PB-01, oracle: Hypothesis' own RFC 5322 / RFC 1035 address generator
@settings(max_examples=200)
@given(st.emails())
def test_property_generated_address_is_valid_in_either_case(value: str):
    """Test returns true on every generated address, whatever the case of its letters."""
    assert email(value)
    assert email(value.swapcase())


# EM-PB-02, oracle: construction from the dot-atom grammar and `len`
@settings(max_examples=200)
@given(_dot_atoms())
def test_property_dot_atom_is_valid_up_to_64_characters(local_part: str):
    """Test a dot-atom local part is valid exactly when it has at most 64 characters."""
    result = email(f"{local_part}@example.com")
    if len(local_part) <= 64:
        assert result
    else:
        assert isinstance(result, ValidationError)


# EM-PB-03, oracle: `ipaddress.IPv4Address`
@settings(max_examples=200)
@given(st.lists(st.integers(min_value=0, max_value=400), min_size=4, max_size=4))
def test_property_ipv4_literal_agrees_with_ipaddress(numbers: list[int]):
    """Test a bracketed dotted quad is valid exactly when `ipaddress` accepts it."""
    literal = ".".join(str(number) for number in numbers)
    try:
        ipaddress.IPv4Address(literal)
    except ValueError:
        assert isinstance(email(f"user@[{literal}]", ipv4_address=True), ValidationError)
    else:
        assert email(f"user@[{literal}]", ipv4_address=True)
    assert isinstance(email(f"user@[{literal}]"), ValidationError)
    assert isinstance(email(f"user@[{literal}]", ipv6_address=True), ValidationError)


# EM-PB-04, oracle: `ipaddress.IPv6Address` (compressed and exploded text forms)
@settings(max_examples=200)
@given(st.ip_addresses(v=6))
def test_property_ipv6_literal_needs_its_flag(address: ipaddress.IPv6Address):
    """Test a bracketed IPv6 address is rejected unless `ipv6_address` is set."""
    for literal in (address.compressed, address.exploded):
        assert isinstance(email(f"user@[{literal}]"), ValidationError)
        assert isinstance(email(f"user@[{literal}]", ipv4_address=True), ValidationError)


# EM-PB-05, oracle: no control character or space exists in the unquoted Mailbox grammar
@settings(max_examples=200)
@given(st.emails(), st.sampled_from(CONTROLS_AND_SPACE), st.data())
def test_property_inserted_control_or_space_invalidates(value: str, char: str, data: st.DataObject):
    """Test a control character or space inserted anywhere makes a valid address invalid."""
    position = data.draw(st.integers(min_value=0, max_value=len(value)))
    assert isinstance(email(value[:position] + char + value[position:]), ValidationError)


# EM-PB-06, oracle: `str.count` (the generated parts hold no quote, so every `@` is unquoted)
@settings(max_examples=200)
@given(
    st.lists(st.text(alphabet=ATEXT + ".", max_size=12), min_size=1, max_size=5)
    .filter(lambda parts: len(parts) != 2)
    .map("@".join)
)
def test_property_at_sign_count_other_than_one_is_invalid(value: str):
    """Test returns failed validation on any unquoted text with zero or several at-signs."""
    assert isinstance(email(value), ValidationError)
