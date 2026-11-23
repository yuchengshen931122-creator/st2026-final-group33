"""Specification-based tests for IP Address."""

# standard
from ipaddress import IPv4Address, IPv4Network, IPv6Address
import re
from typing import List, Optional

# external
from hypothesis import (
    assume,
    given,
    settings,
    strategies as st,
)
import pytest

# local
from validators import ValidationError, ipv4, ipv6

# --- oracles ---------------------------------------------------------------------------------

# RFC 3986 section 3.2.2 ABNF (the grammar RFC 4291 section 2.2 describes in prose),
# transcribed rule by rule: dec-octet, IPv4address, h16, ls32 and IPv6address.
_DEC_OCTET = r"(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])"
_IPV4_ABNF = rf"{_DEC_OCTET}(?:\.{_DEC_OCTET}){{3}}"
_H16 = r"[0-9A-Fa-f]{1,4}"
_LS32 = rf"(?:{_H16}:{_H16}|{_IPV4_ABNF})"
_IPV6_ABNF = "|".join(
    (
        rf"(?:{_H16}:){{6}}{_LS32}",
        rf"::(?:{_H16}:){{5}}{_LS32}",
        rf"(?:{_H16})?::(?:{_H16}:){{4}}{_LS32}",
        rf"(?:(?:{_H16}:){{0,1}}{_H16})?::(?:{_H16}:){{3}}{_LS32}",
        rf"(?:(?:{_H16}:){{0,2}}{_H16})?::(?:{_H16}:){{2}}{_LS32}",
        rf"(?:(?:{_H16}:){{0,3}}{_H16})?::{_H16}:{_LS32}",
        rf"(?:(?:{_H16}:){{0,4}}{_H16})?::{_LS32}",
        rf"(?:(?:{_H16}:){{0,5}}{_H16})?::{_H16}",
        rf"(?:(?:{_H16}:){{0,6}}{_H16})?::",
    )
)

# RFC 1918 section 3 private address space.
_RFC1918 = (
    IPv4Network("10.0.0.0/8"),
    IPv4Network("172.16.0.0/12"),
    IPv4Network("192.168.0.0/16"),
)


def _documented_class(address: IPv4Address) -> Optional[bool]:
    # True: private/local/loopback/broadcast, False: public, None: the docstring is silent.
    if (
        address.is_loopback
        or address.is_link_local
        or address.is_reserved
        or address.is_unspecified
        or any(address in network for network in _RFC1918)
    ):
        return True
    if address.is_global and not address.is_multicast:
        return False
    return None


# --- strategies ------------------------------------------------------------------------------

_IPV4_INTEGERS = st.integers(0, 2**32 - 1)
_IPV4_TEXT = _IPV4_INTEGERS.map(lambda number: str(IPv4Address(number)))

# First and second octets that sit on the edge of a documented address class.
_EDGE_FIRST = st.sampled_from([0, 9, 10, 11, 126, 127, 128, 169, 172, 192, 223, 240, 255])
_EDGE_SECOND = st.sampled_from([0, 15, 16, 31, 32, 167, 168, 169, 253, 254, 255])
_OCTET = st.integers(0, 255)
_CLASSED_IPV4_TEXT = st.tuples(_EDGE_FIRST | _OCTET, _EDGE_SECOND | _OCTET, _OCTET, _OCTET).map(
    lambda octets: ".".join(map(str, octets))
)

_IPV6_GROUPS = st.lists(
    st.sampled_from([0, 0xFFFF]) | st.integers(0, 0xFFFF), min_size=8, max_size=8
)


def _ipv6_from_groups(groups: List[int]) -> IPv6Address:
    return IPv6Address(int("".join(f"{group:04x}" for group in groups), 16))


def _ipv6_text_forms(groups: List[int]) -> List[str]:
    # RFC 4291 section 2.2 forms 1 (full), 2 (compressed) and 3 (dotted-decimal tail).
    address = _ipv6_from_groups(groups)
    head = ":".join(f"{group:x}" for group in groups[:6])
    tail = IPv4Address(groups[6] << 16 | groups[7])
    return [address.exploded, address.compressed, address.compressed.upper(), f"{head}:{tail}"]


_IPV6_TEXT = _IPV6_GROUPS.map(_ipv6_text_forms).flatmap(st.sampled_from)


@st.composite
def _mutated(draw: st.DrawFn, base: st.SearchStrategy[str], alphabet: str) -> str:
    # A well-formed address, possibly damaged by one insertion, deletion or substitution.
    text = draw(base)
    kind = draw(st.sampled_from(["keep", "insert", "delete", "replace"]))
    if kind == "keep":
        return text
    index = draw(st.integers(0, len(text)))
    if kind == "delete":
        return text[:index] + text[index + 1 :]
    char = draw(st.sampled_from(alphabet))
    if kind == "insert":
        return text[:index] + char + text[index:]
    return text[:index] + char + text[index + 1 :]


# --- ipv4: text form -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("0.0.0.0", id="IP-BV-01"),
        pytest.param("255.255.255.255", id="IP-BV-02"),
        pytest.param("9.10.99.100", id="IP-BV-03a"),
        pytest.param("199.200.249.250", id="IP-BV-03b"),
    ],
)
def test_returns_true_on_ipv4_octet_boundary(address: str):
    """Test returns true on ipv4 address with octets on a boundary."""
    assert ipv4(address)
    assert ipv4(address, cidr=False)


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("-1.0.0.0", id="IP-BV-01a"),
        pytest.param("0.0.0.-1", id="IP-BV-01b"),
        pytest.param("256.0.0.0", id="IP-BV-02a"),
        pytest.param("0.0.0.256", id="IP-BV-02b"),
        pytest.param("1000.1.1.1", id="IP-BV-03c"),
        pytest.param("0000.0.0.0", id="IP-BV-03d"),
        pytest.param("1.2.3", id="IP-BV-04a"),
        pytest.param("1.2.3.4.5", id="IP-BV-04b"),
        pytest.param("1..3.4", id="IP-EP-02a"),
        pytest.param("1.2.3.", id="IP-EP-02b"),
        pytest.param(".1.2.3", id="IP-EP-02c"),
        pytest.param("01.2.3.4", id="IP-EP-03a"),
        pytest.param("1.2.3.00", id="IP-EP-03b"),
        pytest.param("+1.2.3.4", id="IP-EP-04"),
        pytest.param("0x7f.0.0.1", id="IP-EP-05"),
        pytest.param("\N{FULLWIDTH DIGIT ONE}.1.1.1", id="IP-EP-06"),
        pytest.param(" 1.2.3.4", id="IP-EP-07a"),
        pytest.param("1.2.3.4 ", id="IP-EP-07b"),
        pytest.param("1.2.3.4\n", id="IP-EP-07c"),
        pytest.param(" ", id="IP-EP-07d"),
        pytest.param("", id="IP-EP-08"),
        pytest.param("2130706433", id="IP-EP-09a"),
        pytest.param("127.1", id="IP-EP-09b"),
    ],
)
def test_returns_failed_validation_on_malformed_ipv4_address(address: str):
    """Test returns failed validation on malformed ipv4 address."""
    assert isinstance(ipv4(address), ValidationError)
    assert isinstance(ipv4(address, cidr=False), ValidationError)


# --- ipv4: CIDR prefix -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("1.1.1.1/31", id="IP-BV-05a"),
        pytest.param("1.1.1.1/32", id="IP-BV-05b"),
    ],
)
def test_returns_true_on_ipv4_prefix_length_upper_boundary(address: str):
    """Test returns true on ipv4 prefix length at the upper boundary."""
    assert ipv4(address)
    assert ipv4(address, strict=True)


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("1.1.1.1/", id="IP-EP-10a"),
        pytest.param("/24", id="IP-EP-10b"),
        pytest.param("1.1.1.1/a", id="IP-EP-11a"),
        pytest.param("1.1.1.1/+24", id="IP-EP-11b"),
        pytest.param("1.1.1.1/ 24", id="IP-EP-11c"),
        pytest.param("1.1.1.1/24/24", id="IP-EP-12"),
    ],
)
def test_returns_failed_validation_on_malformed_ipv4_prefix(address: str):
    """Test returns failed validation on malformed ipv4 CIDR prefix."""
    assert isinstance(ipv4(address), ValidationError)
    assert isinstance(ipv4(address, strict=True), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-IP-1: dotted netmask/hostmask after the slash is accepted as CIDR notation",
)
@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("192.168.1.0/255.255.255.0", id="IP-EP-13a"),
        pytest.param("192.168.1.0/0.0.0.255", id="IP-EP-13b"),
    ],
)
def test_returns_failed_validation_on_ipv4_mask_instead_of_prefix_length(address: str):
    """Test returns failed validation on ipv4 address followed by a dotted mask."""
    assert isinstance(ipv4(address, strict=True), ValidationError)


# --- ipv4: cidr / strict / host_bit decision table -------------------------------------------


@pytest.mark.parametrize(
    ("address", "cidr", "strict", "host_bit"),
    [
        pytest.param("8.8.8.8", False, False, True, id="IP-DT-01a"),
        pytest.param("8.8.8.8", False, False, False, id="IP-DT-01b"),
        pytest.param("192.168.1.1", True, False, False, id="IP-DT-05"),
        pytest.param("192.168.1.1/24", True, False, True, id="IP-DT-06"),
        pytest.param("192.168.1.0/24", True, False, False, id="IP-DT-08"),
        pytest.param("1.1.1.0/31", True, False, False, id="IP-BV-06a"),
        pytest.param("1.1.1.1/32", True, False, False, id="IP-BV-06b"),
        pytest.param("128.0.0.0/1", True, False, False, id="IP-BV-07a"),
        pytest.param("0.0.0.0/0", True, False, False, id="IP-BV-07b"),
    ],
)
def test_returns_true_on_ipv4_flag_combination(
    address: str, cidr: bool, strict: bool, host_bit: bool
):
    """Test returns true on ipv4 address satisfying every flag."""
    assert ipv4(address, cidr=cidr, strict=strict, host_bit=host_bit)


@pytest.mark.parametrize(
    ("address", "cidr", "strict", "host_bit"),
    [
        pytest.param("8.8.8.8/32", False, False, True, id="IP-DT-02"),
        pytest.param("8.8.8.8", True, True, True, id="IP-DT-03"),
        pytest.param("192.168.1.1/24", True, False, False, id="IP-DT-07"),
        pytest.param("1.1.1.1/31", True, False, False, id="IP-BV-06c"),
        pytest.param("128.0.0.0/0", True, False, False, id="IP-BV-07c"),
    ],
)
def test_returns_failed_validation_on_ipv4_flag_combination(
    address: str, cidr: bool, strict: bool, host_bit: bool
):
    """Test returns failed validation on ipv4 address violating one flag."""
    assert isinstance(ipv4(address, cidr=cidr, strict=strict, host_bit=host_bit), ValidationError)


# --- ipv4: private flag ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("10.0.0.0", id="IP-BV-08a"),
        pytest.param("10.255.255.255", id="IP-BV-08b"),
        pytest.param("172.16.0.0", id="IP-BV-09a"),
        pytest.param("172.31.255.255", id="IP-BV-09b"),
        pytest.param("192.168.0.0", id="IP-BV-10a"),
        pytest.param("192.168.255.255", id="IP-BV-10b"),
        pytest.param("169.254.0.0", id="IP-BV-11a"),
        pytest.param("169.254.255.255", id="IP-BV-11b"),
        pytest.param("127.0.0.0", id="IP-BV-12a"),
        pytest.param("127.255.255.255", id="IP-BV-12b"),
        pytest.param("224.0.0.0", id="IP-BV-13a"),
        pytest.param("239.255.255.255", id="IP-BV-14a"),
        pytest.param("240.0.0.0", id="IP-BV-14b"),
        pytest.param("255.255.255.255", id="IP-BV-14c"),
        pytest.param("172.20.10.5", id="IP-EP-14"),
        pytest.param("10.0.0.0/8", id="IP-EP-15a"),
    ],
)
def test_non_public_ipv4_address_satisfies_private_true_only(address: str):
    """Test private, local, loopback and broadcast ipv4 addresses pass only as private."""
    assert ipv4(address, private=None)
    assert ipv4(address, private=True)
    assert isinstance(ipv4(address, private=False), ValidationError)


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("9.255.255.255", id="IP-BV-08c"),
        pytest.param("11.0.0.0", id="IP-BV-08d"),
        pytest.param("172.15.255.255", id="IP-BV-09c"),
        pytest.param("172.32.0.0", id="IP-BV-09d"),
        pytest.param("192.167.255.255", id="IP-BV-10c"),
        pytest.param("192.169.0.0", id="IP-BV-10d"),
        pytest.param("169.253.255.255", id="IP-BV-11c"),
        pytest.param("169.255.0.0", id="IP-BV-11d"),
        pytest.param("126.255.255.255", id="IP-BV-12c"),
        pytest.param("128.0.0.0", id="IP-BV-12d"),
        pytest.param("223.255.255.255", id="IP-BV-13b"),
        pytest.param("8.8.8.0/24", id="IP-EP-15b"),
        pytest.param("100.0.0.1", id="IP-EP-16a"),
        pytest.param("172.160.0.1", id="IP-EP-16b"),
        pytest.param("193.168.0.1", id="IP-EP-16c"),
    ],
)
def test_public_ipv4_address_satisfies_private_false_only(address: str):
    """Test public ipv4 addresses pass only as not private."""
    assert ipv4(address, private=None)
    assert ipv4(address, private=False)
    assert isinstance(ipv4(address, private=True), ValidationError)


@pytest.mark.parametrize(
    ("address", "private"),
    [
        pytest.param("10.0.0.256", True, id="IP-EP-17a"),
        pytest.param("192.168.1", True, id="IP-EP-17b"),
        pytest.param("10.0.0.1/33", True, id="IP-EP-17c"),
        pytest.param("256.1.1.1", False, id="IP-EP-17d"),
    ],
)
def test_returns_failed_validation_on_invalid_ipv4_address_with_private_flag(
    address: str, private: bool
):
    """Test returns failed validation on invalid ipv4 address whatever the private flag."""
    assert isinstance(ipv4(address, private=private), ValidationError)


@pytest.mark.parametrize(
    ("address", "cidr", "strict", "host_bit"),
    [
        pytest.param("10.0.0.1", False, False, True, id="IP-DT-09a"),
        pytest.param("10.0.0.0/8", True, True, False, id="IP-DT-09b"),
    ],
)
def test_returns_true_on_private_ipv4_address_satisfying_other_flags(
    address: str, cidr: bool, strict: bool, host_bit: bool
):
    """Test returns true on private ipv4 address satisfying every other flag."""
    assert ipv4(address, cidr=cidr, strict=strict, private=True, host_bit=host_bit)


@pytest.mark.parametrize(
    ("address", "cidr", "strict", "host_bit"),
    [
        pytest.param("10.0.0.1/8", False, False, True, id="IP-DT-09c"),
        pytest.param("10.0.0.1", True, True, True, id="IP-DT-09d"),
        pytest.param("10.0.0.1/8", True, False, False, id="IP-DT-09e"),
        pytest.param("8.8.8.8", False, False, True, id="IP-DT-09f"),
    ],
)
def test_returns_failed_validation_on_private_ipv4_address_violating_other_flags(
    address: str, cidr: bool, strict: bool, host_bit: bool
):
    """Test returns failed validation on ipv4 address failing private or another flag."""
    assert isinstance(
        ipv4(address, cidr=cidr, strict=strict, private=True, host_bit=host_bit), ValidationError
    )


# --- ipv6: text form -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("0:0:0:0:0:0:0:0", id="IP-BV-15a"),
        pytest.param("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff", id="IP-BV-15b"),
        pytest.param("1:2:3::5:6:7:8", id="IP-BV-17a"),
        pytest.param("::2:3:4:5:6:7:8", id="IP-BV-17b"),
        pytest.param("1:2:3:4:5:6:1.2.3.4", id="IP-BV-18a"),
        pytest.param("1:2:3:4:5::1.2.3.4", id="IP-BV-18b"),
        pytest.param("2001:DB8::AbCd", id="IP-EP-19"),
    ],
)
def test_returns_true_on_ipv6_text_form_boundary(address: str):
    """Test returns true on ipv6 address at a text form boundary."""
    assert ipv6(address)
    assert ipv6(address, cidr=False)


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("1:2:3:4:5:6:7", id="IP-BV-16"),
        pytest.param("1:2:3:4::5:6:7:8", id="IP-BV-17c"),
        pytest.param("1:2:3:4:5:1.2.3.4", id="IP-BV-18c"),
        pytest.param("1:2:3:4:5:6:7:1.2.3.4", id="IP-BV-18d"),
        pytest.param("1:2:3:4:5:6::1.2.3.4", id="IP-BV-18e"),
        pytest.param("", id="IP-EP-08"),
        pytest.param("2001:db8::12g4", id="IP-EP-20a"),
        pytest.param("::\N{FULLWIDTH DIGIT ONE}", id="IP-EP-20b"),
        pytest.param("1:::2", id="IP-EP-21"),
        pytest.param("1:2:3:4:5:6:7:", id="IP-EP-22a"),
        pytest.param(":2:3:4:5:6:7:8", id="IP-EP-22b"),
        pytest.param("1.2.3.4::", id="IP-EP-23a"),
        pytest.param("::1.2.3.4:1", id="IP-EP-23b"),
        pytest.param("::ffff:256.0.0.1", id="IP-EP-24a"),
        pytest.param("::ffff:1.2.3", id="IP-EP-24b"),
        pytest.param(" ::1", id="IP-EP-25a"),
        pytest.param("::1 ", id="IP-EP-25b"),
        pytest.param("::1\n", id="IP-EP-25c"),
        pytest.param("fe80::1%", id="IP-EP-26a"),
        pytest.param("fe80::1%eth0%eth1", id="IP-EP-26b"),
        pytest.param("[::1]", id="IP-EP-27"),
    ],
)
def test_returns_failed_validation_on_malformed_ipv6_address(address: str):
    """Test returns failed validation on malformed ipv6 address."""
    assert isinstance(ipv6(address), ValidationError)
    assert isinstance(ipv6(address, cidr=False), ValidationError)


# --- ipv6: CIDR prefix and flags -------------------------------------------------------------


@pytest.mark.parametrize(
    ("address",),
    [
        pytest.param("::1/", id="IP-EP-28a"),
        pytest.param("/64", id="IP-EP-28b"),
        pytest.param("::1/a", id="IP-EP-28c"),
        pytest.param("::1/+64", id="IP-EP-28d"),
        pytest.param("::1/64/64", id="IP-EP-28e"),
        pytest.param("::1/ffff::", id="IP-EP-28f"),
    ],
)
def test_returns_failed_validation_on_malformed_ipv6_prefix(address: str):
    """Test returns failed validation on malformed ipv6 CIDR prefix."""
    assert isinstance(ipv6(address), ValidationError)
    assert isinstance(ipv6(address, strict=True), ValidationError)


@pytest.mark.parametrize(
    ("address", "cidr", "strict", "host_bit"),
    [
        pytest.param("2001:db8::1", False, False, True, id="IP-DT-01"),
        pytest.param("2001:db8::/32", True, True, False, id="IP-DT-04"),
        pytest.param("2001:db8::1", True, False, False, id="IP-DT-05"),
        pytest.param("2001:db8::1/32", True, False, True, id="IP-DT-06"),
        pytest.param("2001:db8::/32", True, False, False, id="IP-DT-08"),
        pytest.param("::1/127", True, True, True, id="IP-BV-19"),
        pytest.param("::2/127", True, False, False, id="IP-BV-20a"),
        pytest.param("::1/128", True, False, False, id="IP-BV-20b"),
        pytest.param("8000::/1", True, False, False, id="IP-BV-21a"),
        pytest.param("::/0", True, False, False, id="IP-BV-21b"),
    ],
)
def test_returns_true_on_ipv6_flag_combination(
    address: str, cidr: bool, strict: bool, host_bit: bool
):
    """Test returns true on ipv6 address satisfying every flag."""
    assert ipv6(address, cidr=cidr, strict=strict, host_bit=host_bit)


@pytest.mark.parametrize(
    ("address", "cidr", "strict", "host_bit"),
    [
        pytest.param("2001:db8::1/128", False, False, True, id="IP-DT-02"),
        pytest.param("2001:db8::1", True, True, True, id="IP-DT-03"),
        pytest.param("2001:db8::1/32", True, False, False, id="IP-DT-07"),
        pytest.param("::1/127", True, False, False, id="IP-BV-20c"),
        pytest.param("8000::/0", True, False, False, id="IP-BV-21c"),
    ],
)
def test_returns_failed_validation_on_ipv6_flag_combination(
    address: str, cidr: bool, strict: bool, host_bit: bool
):
    """Test returns failed validation on ipv6 address violating one flag."""
    assert isinstance(ipv6(address, cidr=cidr, strict=strict, host_bit=host_bit), ValidationError)


# --- property-based tests --------------------------------------------------------------------


@settings(max_examples=200)
@given(text=_mutated(_IPV4_TEXT, "0123456789. +-ax:"))
def test_ipv4_syntax_agrees_with_rfc3986_grammar(text: str):
    """Test ipv4 accepts exactly the strings of the RFC 3986 IPv4address rule (IP-PB-01)."""
    expected = re.fullmatch(_IPV4_ABNF, text) is not None
    assert bool(ipv4(text)) == expected
    assert bool(ipv4(text, cidr=False)) == expected


@settings(max_examples=200)
@given(number=_IPV4_INTEGERS)
def test_ipv4_accepts_every_address_rendered_by_ipaddress(number: int):
    """Test ipv4 accepts every address rendered by the ipaddress module (IP-PB-02)."""
    text = str(IPv4Address(number))
    assert ipv4(text)
    assert ipv4(text, cidr=False)
    assert ipv4(f"{text}/32", strict=True, host_bit=False)
    assert isinstance(ipv6(text), ValidationError)


@settings(max_examples=200)
@given(number=_IPV4_INTEGERS, prefix=st.integers(0, 32), aligned=st.booleans())
def test_ipv4_host_bit_false_requires_block_aligned_address(
    number: int, prefix: int, aligned: bool
):
    """Test ipv4 host_bit=False passes exactly the multiples of the block size (IP-PB-03)."""
    block_size = 2 ** (32 - prefix)
    if aligned:
        number -= number % block_size
    text = f"{IPv4Address(number)}/{prefix}"
    assert ipv4(text, strict=True)
    assert bool(ipv4(text, strict=True, host_bit=False)) == (number % block_size == 0)


@settings(max_examples=200)
@given(
    number=_IPV4_INTEGERS,
    groups=_IPV6_GROUPS,
    ipv4_prefix=st.integers(33, 999),
    ipv6_prefix=st.integers(129, 999),
)
def test_rejects_prefix_length_above_address_width(
    number: int, groups: List[int], ipv4_prefix: int, ipv6_prefix: int
):
    """Test prefix lengths above 32 (ipv4) and 128 (ipv6) are always rejected (IP-PB-04)."""
    assert isinstance(ipv4(f"{IPv4Address(number)}/{ipv4_prefix}"), ValidationError)
    assert isinstance(ipv6(f"{_ipv6_from_groups(groups)}/{ipv6_prefix}"), ValidationError)


@settings(max_examples=200)
@given(text=_CLASSED_IPV4_TEXT)
def test_ipv4_private_flag_agrees_with_ipaddress_classes(text: str):
    """Test ipv4 private flag follows the address class given by ipaddress (IP-PB-05)."""
    non_public = _documented_class(IPv4Address(text))
    assume(non_public is not None)
    assert bool(ipv4(text, private=True)) == non_public
    assert bool(ipv4(text, private=False)) != non_public


@settings(max_examples=200)
@given(text=_CLASSED_IPV4_TEXT)
def test_ipv4_private_true_and_false_partition_valid_addresses(text: str):
    """Test every valid ipv4 address is either private or public, never both (IP-PB-06)."""
    assert ipv4(text, private=None)
    assert bool(ipv4(text, private=True)) != bool(ipv4(text, private=False))


@settings(max_examples=200)
@given(groups=_IPV6_GROUPS)
def test_ipv6_accepts_every_text_form_of_an_address(groups: List[int]):
    """Test ipv6 accepts the full, compressed and dotted-tail forms of an address (IP-PB-07)."""
    for text in _ipv6_text_forms(groups):
        assert ipv6(text)
        assert ipv6(text, cidr=False)
        assert ipv6(f"{text}/128", strict=True, host_bit=False)
        assert isinstance(ipv4(text), ValidationError)


@settings(max_examples=200)
@given(text=_mutated(_IPV6_TEXT, "0123456789abcdefABCDEFg:. -"))
def test_ipv6_syntax_agrees_with_rfc3986_grammar(text: str):
    """Test ipv6 accepts exactly the strings of the RFC 3986 IPv6address rule (IP-PB-08)."""
    expected = re.fullmatch(_IPV6_ABNF, text) is not None
    assert bool(ipv6(text)) == expected
    assert bool(ipv6(text, cidr=False)) == expected


@settings(max_examples=200)
@given(groups=_IPV6_GROUPS, prefix=st.integers(0, 128), aligned=st.booleans())
def test_ipv6_host_bit_false_requires_block_aligned_address(
    groups: List[int], prefix: int, aligned: bool
):
    """Test ipv6 host_bit=False passes exactly the multiples of the block size (IP-PB-09)."""
    number = int(_ipv6_from_groups(groups))
    block_size = 2 ** (128 - prefix)
    if aligned:
        number -= number % block_size
    text = f"{IPv6Address(number)}/{prefix}"
    assert ipv6(text, strict=True)
    assert bool(ipv6(text, strict=True, host_bit=False)) == (number % block_size == 0)
