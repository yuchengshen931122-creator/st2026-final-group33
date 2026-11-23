"""Test Hostname against its specification (RFC 952, 1123, 1034, 1035, 2782 and 3986)."""

# standard
from ipaddress import AddressValueError, IPv4Address, IPv6Address

# external
from hypothesis import (
    assume,
    given,
    settings,
    strategies as st,
)
import pytest

# local
from validators import ValidationError, hostname

# flag settings that switch one kind of host, or the port, off
_NO_SIMPLE = {"maybe_simple": False}
_NO_IPV4 = {"skip_ipv4_addr": True}
_NO_IPV6 = {"skip_ipv6_addr": True}
_NO_PORT = {"may_have_port": False}

# one valid host of each kind that may be followed by a port
_HOSTS = ("ubuntu-pc", "example.com", "127.0.0.1", "[::1]")

# one valid value of each kind, with and without a port
_VALID_VALUES = (
    "ubuntu-pc",
    "ubuntu-pc:443",
    "example.com",
    "example.com:443",
    "12.12.12.12",
    "12.12.12.12:80",
    "dead:beef::42:1",
    "[::1]:22",
)

# letters, digits and hyphen: the host name alphabet of RFC 952 and RFC 1123
_LDH = "abcdefghijklmnopqrstuvwxyz0123456789-"

# labels of 1 to 32 characters from that alphabet, half of them with a hyphen at either end
_LABELS = st.tuples(
    st.sampled_from(("", "-")),
    st.text(alphabet=_LDH, min_size=1, max_size=30),
    st.sampled_from(("", "-")),
).map("".join)


def _assert_verdict(result: object, expected: bool):
    """Assert that the result of the validator agrees with the oracle."""
    if expected:
        assert result is True
    else:
        assert isinstance(result, ValidationError)


@st.composite
def _values_with_one_blank(draw: st.DrawFn):
    """Generate a valid value with one blank character inserted at any position."""
    value = draw(st.sampled_from(_VALID_VALUES))
    index = draw(st.integers(0, len(value)))
    blank = draw(st.sampled_from(" \t\n\r\v\f"))
    return value[:index] + blank + value[index:]


@pytest.mark.parametrize(
    "value",
    [
        # host names are case-insensitive (RFC 952, RFC 1035 2.3.3)
        pytest.param("UBUNTU-PC", id="HN-EP-02-simple"),
        pytest.param("EXAMPLE.COM", id="HN-EP-02-dotted"),
        # hyphens may repeat inside a label (RFC 952 grammar)
        pytest.param("a--b", id="HN-EP-03"),
        # ip addresses w/o port
        pytest.param("12.12.12.12", id="HN-EP-07"),
        pytest.param("dead:beef:0:0:0:0000:42:1", id="HN-EP-08-full"),
        pytest.param("::1", id="HN-EP-08-compressed"),
        pytest.param("::ffff:1.2.3.4", id="HN-EP-08-ipv4-mapped"),
        pytest.param("DEAD:BEEF::1", id="HN-EP-08-upper-hex"),
    ],
)
def test_returns_true_on_each_kind_of_host(value: str):
    """Test returns true on each kind of host with default flags."""
    assert hostname(value)


@pytest.mark.parametrize(
    "value",
    [
        # bad (simple hostname and domain name)
        pytest.param("my_host", id="HN-EP-04"),
        pytest.param(".example.com", id="HN-EP-06-leading-dot"),
        pytest.param("example..com", id="HN-EP-06-double-dot"),
        # bad (ipv6 addr)
        pytest.param("1::2::3", id="HN-EP-09"),
        pytest.param("dead:beef:0:0:0:0:42:1:5731", id="HN-EP-11"),
        pytest.param("[::1:22", id="HN-EP-12-missing-close"),
        # bad (no host in front of the port)
        pytest.param(":80", id="HN-EP-14-no-host"),
        pytest.param("[]:80", id="HN-EP-14-empty-brackets"),
        # bad (a network, not a host)
        pytest.param("1.2.3.4/24", id="HN-EP-18"),
        # bad (other parts of a URL)
        pytest.param("http://example.com", id="HN-EP-19-scheme"),
        pytest.param("user@example.com", id="HN-EP-19-userinfo"),
        pytest.param("example.com/path", id="HN-EP-19-path"),
        # bad (empty or blank)
        pytest.param("", id="HN-EP-20"),
        pytest.param(" ", id="HN-EP-21-only"),
        pytest.param(" example.com", id="HN-EP-21-leading"),
        pytest.param("example.com ", id="HN-EP-21-trailing"),
        pytest.param("exam ple.com", id="HN-EP-21-embedded"),
        pytest.param("ubuntu-pc: 443", id="HN-EP-21-before-port"),
    ],
)
def test_returns_failed_validation_on_malformed_host(value: str):
    """Test returns failed validation on malformed host."""
    assert isinstance(hostname(value), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        # a port is a sequence of ASCII digits (RFC 3986 3.2.3)
        pytest.param("ubuntu-pc:http", id="HN-EP-15-letters"),
        pytest.param("127.0.0.1:+80", id="HN-EP-15-sign"),
        pytest.param("ubuntu-pc:80.0", id="HN-EP-15-fraction"),
        pytest.param("example.com:0x50", id="HN-EP-15-hex"),
        pytest.param("example.com:٨٠", id="HN-EP-15-arabic-indic-digits"),
        pytest.param("[::1]:８０", id="HN-EP-15-fullwidth-digits"),
        # colon w/o port number
        pytest.param("ubuntu-pc:", id="HN-EP-16-simple"),
        pytest.param("example.com:", id="HN-EP-16-dotted"),
        pytest.param("[::1]:", id="HN-EP-16-ipv6"),
        # two ports
        pytest.param("example.com:80:80", id="HN-EP-17-dotted"),
        pytest.param("[::1]:22:33", id="HN-EP-17-ipv6"),
    ],
)
def test_returns_failed_validation_on_malformed_port(value: str):
    """Test returns failed validation on malformed port."""
    assert isinstance(hostname(value), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        # lower bound: 1
        pytest.param("ubuntu-pc:1", id="HN-BV-04-on-simple"),
        pytest.param("[::1]:1", id="HN-BV-04-on-ipv6"),
        pytest.param("example.com:2", id="HN-BV-04-inside"),
        # upper bound: 65535
        pytest.param("ubuntu-pc:65535", id="HN-BV-05-on-simple"),
        pytest.param("127.0.0.1:65535", id="HN-BV-05-on-ipv4"),
        pytest.param("[::1]:65535", id="HN-BV-05-on-ipv6"),
        pytest.param("example.com:65534", id="HN-BV-05-inside"),
        # the number of digits changes
        pytest.param("ubuntu-pc:9", id="HN-BV-06-one-digit"),
        pytest.param("ubuntu-pc:10", id="HN-BV-06-two-digits"),
        pytest.param("example.com:9999", id="HN-BV-06-four-digits"),
        pytest.param("example.com:10000", id="HN-BV-06-five-digits"),
    ],
)
def test_returns_true_on_port_within_bounds(value: str):
    """Test returns true on port within bounds."""
    assert hostname(value)


@pytest.mark.parametrize(
    "value",
    [
        # port 0 is reserved
        pytest.param("ubuntu-pc:0", id="HN-BV-04-outside-simple"),
        pytest.param("127.0.0.1:0", id="HN-BV-04-outside-ipv4"),
        pytest.param("[::1]:0", id="HN-BV-04-outside-ipv6"),
        # a port has 16 bits
        pytest.param("ubuntu-pc:65536", id="HN-BV-05-outside-simple"),
        pytest.param("example.com:65536", id="HN-BV-05-outside-dotted"),
        pytest.param("127.0.0.1:65536", id="HN-BV-05-outside-ipv4"),
        pytest.param("[::1]:65536", id="HN-BV-05-outside-ipv6"),
    ],
)
def test_returns_failed_validation_on_port_beyond_bounds(value: str):
    """Test returns failed validation on port beyond bounds."""
    assert isinstance(hostname(value), ValidationError)


@pytest.mark.parametrize(
    ("value", "rfc_1034"),
    [
        # label length: at least 1 character
        pytest.param("a", False, id="HN-BV-01-on"),
        pytest.param("a:80", False, id="HN-BV-01-on-port"),
        pytest.param("a.", True, id="HN-BV-01-on-dot"),
        pytest.param("ab", False, id="HN-BV-01-inside"),
        # a hyphen may be the second and the second to last character
        pytest.param("a-b", False, id="HN-BV-03-inside"),
    ],
)
def test_returns_true_on_simple_hostname_within_label_bounds(value: str, rfc_1034: bool):
    """Test returns true on simple hostname within label bounds."""
    assert hostname(value, rfc_1034=rfc_1034)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-HOSTNAME-1: simple hostname of 62 or 63 characters is rejected, limit is 63",
)
@pytest.mark.parametrize(
    ("value", "rfc_1034"),
    [
        # label length: at most 63 characters (RFC 1035 2.3.4, RFC 1123 2.1)
        pytest.param("a" * 62, False, id="HN-BV-02-inside"),
        pytest.param("a" * 63, False, id="HN-BV-02-on"),
        pytest.param("a" * 63 + ":80", False, id="HN-BV-02-on-port"),
        pytest.param("a" * 63 + ".", True, id="HN-BV-02-on-dot"),
    ],
)
def test_returns_true_on_simple_hostname_of_62_or_63_characters(value: str, rfc_1034: bool):
    """Test returns true on simple hostname of 62 or 63 characters."""
    assert hostname(value, rfc_1034=rfc_1034)


@pytest.mark.parametrize(
    ("value", "rfc_1034"),
    [
        # label length: 64 characters
        pytest.param("a" * 64, False, id="HN-BV-02-outside"),
        pytest.param("a" * 64 + ":80", False, id="HN-BV-02-outside-port"),
        pytest.param("a" * 64 + ".", True, id="HN-BV-02-outside-dot"),
        # a hyphen must not be the first or the last character of a label
        pytest.param("-ab", False, id="HN-BV-03-first"),
        pytest.param("ab-", False, id="HN-BV-03-last"),
        pytest.param("ab-.", True, id="HN-BV-03-last-dot"),
        pytest.param("-", False, id="HN-BV-03-only"),
    ],
)
def test_returns_failed_validation_on_simple_hostname_beyond_label_bounds(
    value: str, rfc_1034: bool
):
    """Test returns failed validation on simple hostname beyond label bounds."""
    assert isinstance(hostname(value, rfc_1034=rfc_1034), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        # ipv4 octet: 0 to 255
        pytest.param("0.0.0.0", id="HN-BV-07-min"),
        pytest.param("255.255.255.255", id="HN-BV-07-max"),
        # ipv6: 8 groups of at most ffff
        pytest.param("1:2:3:4:5:6:7:8", id="HN-BV-09-on"),
        pytest.param("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff", id="HN-BV-10-on"),
    ],
)
def test_returns_true_on_ip_address_within_bounds(value: str):
    """Test returns true on IP address within bounds."""
    assert hostname(value)


@pytest.mark.parametrize(
    "value",
    [
        # ipv4 octet above 255
        pytest.param("256.255.255.255", id="HN-BV-07-first-octet"),
        pytest.param("255.255.255.256", id="HN-BV-07-last-octet"),
        # ipv4 w/ 3 or 5 octets
        pytest.param("1.2.3", id="HN-BV-08-three"),
        pytest.param("1.2.3.4.5", id="HN-BV-08-five"),
        # ipv6 w/ 7 or 9 groups
        pytest.param("1:2:3:4:5:6:7", id="HN-BV-09-seven"),
        pytest.param("1:2:3:4:5:6:7:8:9", id="HN-BV-09-nine"),
        # ipv6 group above ffff
        pytest.param("10000::1", id="HN-BV-10-outside"),
    ],
)
def test_returns_failed_validation_on_ip_address_beyond_bounds(value: str):
    """Test returns failed validation on IP address beyond bounds."""
    assert isinstance(hostname(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-HOSTNAME-2: unbalanced or doubled brackets around an IPv6 address are accepted",
)
@pytest.mark.parametrize(
    "value",
    [
        # an IPv6 address is enclosed in exactly one pair of brackets (RFC 3986 3.2.2)
        pytest.param("::1]:22", id="HN-EP-12-missing-open"),
        pytest.param("[[::1]]:22", id="HN-EP-12-doubled"),
        pytest.param("[::1]]:22", id="HN-EP-12-extra-close"),
        pytest.param("[[::1]:22", id="HN-EP-12-extra-open"),
    ],
)
def test_returns_failed_validation_on_unbalanced_brackets(value: str):
    """Test returns failed validation on unbalanced or doubled brackets."""
    assert isinstance(hostname(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-HOSTNAME-3: brackets around a host that is not an IPv6 address are accepted",
)
@pytest.mark.parametrize(
    "value",
    [
        # brackets enclose nothing but an IPv6 address (RFC 3986 3.2.2)
        pytest.param("[127.0.0.1]:80", id="HN-EP-13-ipv4"),
        pytest.param("[example.com]:80", id="HN-EP-13-dotted"),
        pytest.param("[ubuntu-pc]:443", id="HN-EP-13-simple"),
    ],
)
def test_returns_failed_validation_on_brackets_around_non_ipv6_host(value: str):
    """Test returns failed validation on brackets around a host that is not IPv6."""
    assert isinstance(hostname(value), ValidationError)


@pytest.mark.parametrize(
    ("value", "flags"),
    [
        # a flag only switches its own kind of host off
        pytest.param("ubuntu-pc:443", _NO_IPV4 | _NO_IPV6, id="HN-DT-02"),
        pytest.param("example.com", _NO_SIMPLE | _NO_IPV4 | _NO_IPV6, id="HN-DT-03"),
        pytest.param("12.12.12.12:80", _NO_SIMPLE | _NO_IPV6, id="HN-DT-05"),
        pytest.param("::1", _NO_SIMPLE | _NO_IPV4, id="HN-DT-07"),
        pytest.param("[::1]:22", _NO_SIMPLE | _NO_IPV4, id="HN-DT-07-port"),
        # w/o port, the colons of an IPv6 address are not a port
        pytest.param("ubuntu-pc", _NO_PORT, id="HN-DT-09-simple"),
        pytest.param("example.com", _NO_PORT, id="HN-DT-09-dotted"),
        pytest.param("12.12.12.12", _NO_PORT, id="HN-DT-09-ipv4"),
        pytest.param("dead:beef:0:0:0:0000:42:1", _NO_PORT, id="HN-DT-09-ipv6"),
        # an IP address has no TLD
        pytest.param("127.0.0.1", {"consider_tld": True}, id="HN-DT-12-ipv4"),
        pytest.param("[::1]:22", {"consider_tld": True}, id="HN-DT-12-ipv6"),
        # the TLD is the last label in front of the trailing dot
        pytest.param("example.com.", {"consider_tld": True, "rfc_1034": True}, id="HN-DT-13"),
    ],
)
def test_returns_true_on_host_allowed_by_flags(value: str, flags: dict[str, bool]):
    """Test returns true on host allowed by flags."""
    assert hostname(value, **flags)


@pytest.mark.parametrize(
    ("value", "flags"),
    [
        # simple hostname switched off
        pytest.param("ubuntu-pc", _NO_SIMPLE, id="HN-DT-01"),
        pytest.param("ubuntu-pc:443", _NO_SIMPLE, id="HN-DT-01-port"),
        # ipv4 addr switched off
        pytest.param("12.12.12.12", _NO_IPV4, id="HN-DT-04"),
        pytest.param("12.12.12.12:80", _NO_IPV4, id="HN-DT-04-port"),
        # ipv6 addr switched off
        pytest.param("::1", _NO_IPV6, id="HN-DT-06"),
        pytest.param("[::1]:22", _NO_IPV6, id="HN-DT-06-port"),
        # port switched off
        pytest.param("ubuntu-pc:443", _NO_PORT, id="HN-DT-08-simple"),
        pytest.param("example.com:80", _NO_PORT, id="HN-DT-08-dotted"),
        pytest.param("12.12.12.12:80", _NO_PORT, id="HN-DT-08-ipv4"),
        pytest.param("[::1]:22", _NO_PORT, id="HN-DT-08-ipv6"),
        # a trailing dot does not turn a single label into a domain name
        pytest.param("this-pc.", _NO_SIMPLE | {"rfc_1034": True}, id="HN-DT-10"),
        # ".invalid" is never delegated (RFC 6761 6.4)
        pytest.param("example.invalid.", {"consider_tld": True, "rfc_1034": True}, id="HN-DT-13"),
    ],
)
def test_returns_failed_validation_on_host_rejected_by_flags(value: str, flags: dict[str, bool]):
    """Test returns failed validation on host rejected by flags."""
    assert isinstance(hostname(value, **flags), ValidationError)


@pytest.mark.parametrize(
    ("value", "rfc_1034", "rfc_2782"),
    [
        # trailing dot (RFC 1034) w/ port, or left out
        pytest.param("example.com.:80", True, False, id="HN-EP-22-dotted-port"),
        pytest.param("this-pc.:80", True, False, id="HN-EP-22-simple-port"),
        pytest.param("example.com", True, False, id="HN-EP-22-no-dot"),
        # service and protocol labels (RFC 2782)
        pytest.param("_sip._tcp.example.com", False, True, id="HN-EP-24"),
        pytest.param("_sip._tcp.example.com:5060", False, True, id="HN-EP-24-port"),
        # both at once
        pytest.param("_sip._tcp.example.com.", True, True, id="HN-DT-11-both"),
    ],
)
def test_returns_true_on_trailing_dot_or_service_label_allowed_by_flags(
    value: str, rfc_1034: bool, rfc_2782: bool
):
    """Test returns true on trailing dot or service label allowed by flags."""
    assert hostname(value, rfc_1034=rfc_1034, rfc_2782=rfc_2782)


@pytest.mark.parametrize(
    ("value", "rfc_1034", "rfc_2782"),
    [
        # trailing dot is only allowed with rfc_1034
        pytest.param("example.com.", False, False, id="HN-EP-23-dotted"),
        pytest.param("example.com.:80", False, False, id="HN-EP-23-dotted-port"),
        pytest.param("this-pc.:80", False, False, id="HN-EP-23-simple-port"),
        # at most one trailing dot
        pytest.param("example.com..", True, False, id="HN-BV-11-dotted"),
        pytest.param("this-pc..", True, False, id="HN-BV-11-simple"),
        # underscore is only allowed with rfc_2782
        pytest.param("_sip._tcp.example.com", False, False, id="HN-EP-25"),
        # one of the two flags is missing
        pytest.param("_sip._tcp.example.com.", True, False, id="HN-DT-11-rfc-1034-only"),
        pytest.param("_sip._tcp.example.com.", False, True, id="HN-DT-11-rfc-2782-only"),
        pytest.param("_sip._tcp.example.com.", False, False, id="HN-DT-11-neither"),
    ],
)
def test_returns_failed_validation_on_trailing_dot_or_service_label_not_allowed(
    value: str, rfc_1034: bool, rfc_2782: bool
):
    """Test returns failed validation on trailing dot or service label not allowed by flags."""
    assert isinstance(hostname(value, rfc_1034=rfc_1034, rfc_2782=rfc_2782), ValidationError)


@pytest.mark.parametrize(
    ("value", "private"),
    [
        # private and loopback ipv4 addr
        pytest.param("10.0.0.1", True, id="HN-DT-14-private"),
        pytest.param("192.168.1.1:8080", True, id="HN-DT-14-private-port"),
        pytest.param("127.0.0.1", True, id="HN-DT-14-loopback"),
        # public ipv4 addr
        pytest.param("8.8.8.8", False, id="HN-DT-15"),
        pytest.param("8.8.8.8:53", False, id="HN-DT-15-port"),
        # a name is not an IP address
        pytest.param("example.com", True, id="HN-DT-16-dotted"),
        pytest.param("ubuntu-pc:443", False, id="HN-DT-16-simple"),
        # ipv6 addr
        pytest.param("::1", True, id="HN-DT-17"),
        pytest.param("2001:4860:4860::8888", False, id="HN-DT-18"),
    ],
)
def test_returns_true_on_host_consistent_with_private_flag(value: str, private: bool):
    """Test returns true on host consistent with private flag."""
    assert hostname(value, private=private)


@pytest.mark.parametrize(
    ("value", "private"),
    [
        # private and loopback ipv4 addr must be public
        pytest.param("10.0.0.1", False, id="HN-DT-14-private"),
        pytest.param("192.168.1.1:8080", False, id="HN-DT-14-private-port"),
        pytest.param("127.0.0.1:22", False, id="HN-DT-14-loopback-port"),
        # public ipv4 addr must be private
        pytest.param("8.8.8.8", True, id="HN-DT-15"),
        pytest.param("8.8.8.8:53", True, id="HN-DT-15-port"),
    ],
)
def test_returns_failed_validation_on_ipv4_address_contradicting_private_flag(
    value: str, private: bool
):
    """Test returns failed validation on IPv4 address contradicting private flag."""
    assert isinstance(hostname(value, private=private), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-HOSTNAME-4: private flag is ignored when the host is an IPv6 address",
)
@pytest.mark.parametrize(
    ("value", "private"),
    [
        # loopback (RFC 4291 2.5.3) and unique local (RFC 4193) addr must be public
        pytest.param("::1", False, id="HN-DT-17-loopback"),
        pytest.param("[fd12:3456:789a::1]:443", False, id="HN-DT-17-unique-local-port"),
        # global unicast addr must be private
        pytest.param("2001:4860:4860::8888", True, id="HN-DT-18"),
        pytest.param("[2606:4700:4700::1111]:53", True, id="HN-DT-18-port"),
    ],
)
def test_returns_failed_validation_on_ipv6_address_contradicting_private_flag(
    value: str, private: bool
):
    """Test returns failed validation on IPv6 address contradicting private flag."""
    assert isinstance(hostname(value, private=private), ValidationError)


# HN-PB-01: the oracle is the integer range of a port
@given(
    host=st.sampled_from(_HOSTS),
    port=st.one_of(st.integers(0, 70000), st.integers(0, 10**9)),
)
@settings(max_examples=200)
def test_port_is_valid_exactly_from_1_to_65535(host: str, port: int):
    """Test host with a decimal port is valid exactly when the port is from 1 to 65535."""
    value = f"{host}:{port}"
    _assert_verdict(hostname(value), 1 <= port <= 65535)
    assert isinstance(hostname(value, may_have_port=False), ValidationError)


# HN-PB-02: the oracle is the IPv4 parser of the standard library
@given(numbers=st.lists(st.integers(0, 300), min_size=4, max_size=4))
@settings(max_examples=200)
def test_dotted_decimal_host_agrees_with_ipaddress_module(numbers: list[int]):
    """Test four dotted numbers are valid exactly when the standard library reads them as IPv4."""
    value = ".".join(map(str, numbers))
    try:
        IPv4Address(value)
    except AddressValueError:
        expected = False
    else:
        expected = True
    _assert_verdict(hostname(value), expected)
    _assert_verdict(hostname(f"{value}:8080"), expected)
    assert isinstance(hostname(value, skip_ipv4_addr=True), ValidationError)


# HN-PB-03: the oracle is the IPv6 address type of the standard library
@given(address=st.ip_addresses(v=6), port=st.integers(1, 65535))
@settings(max_examples=200)
def test_every_ipv6_address_is_a_valid_host(address: IPv6Address, port: int):
    """Test every IPv6 address is a valid host, bare or in brackets with a port."""
    for text in (address.compressed, address.exploded):
        assert hostname(text)
        assert hostname(f"[{text}]:{port}")
        assert isinstance(hostname(text, skip_ipv6_addr=True), ValidationError)
        assert isinstance(hostname(f"[{text}]:{port}", skip_ipv6_addr=True), ValidationError)


# HN-PB-04: the oracle is the host name grammar of RFC 952, written out by hand; labels stay
# far below 63 characters, that boundary belongs to HN-BV-02
@given(label=_LABELS)
@settings(max_examples=200)
def test_simple_hostname_follows_letter_digit_hyphen_rule(label: str):
    """Test label of letters, digits and hyphens is valid unless a hyphen starts or ends it."""
    assume(not label.isdigit())
    expected = not (label.startswith("-") or label.endswith("-"))
    _assert_verdict(hostname(label), expected)
    _assert_verdict(hostname(label.upper()), expected)


# HN-PB-05: the oracle is constant, no blank is permitted in a name (RFC 952)
@given(value=_values_with_one_blank())
@settings(max_examples=200)
def test_blank_character_anywhere_invalidates_hostname(value: str):
    """Test a blank character inserted anywhere into a valid hostname makes it invalid."""
    assert isinstance(hostname(value), ValidationError)
    assert isinstance(hostname(value, rfc_1034=True, rfc_2782=True), ValidationError)
