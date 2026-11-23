"""Test URL against its specification.

The cases are derived from the docstring of `url`, RFC 3986 (generic URI syntax),
RFC 1034 / RFC 1035 (host names), RFC 1918 (private addresses) and RFC 8089 (file URIs).
Every parameter id names the equivalence class (EP), boundary value (BV), decision table
rule (DT) or property (PB) it belongs to in `docs/strategy/url.md`.
"""

# standard
from ipaddress import IPv4Address, IPv6Address
import string
from typing import Any, Dict, List
from urllib.parse import quote, urlencode

# external
from hypothesis import (
    given,
    settings,
    strategies as st,
)
import pytest

# local
from validators import ValidationError, url

_ALLOWED_SCHEMES = (
    "file",
    "ftp",
    "ftps",
    "git",
    "http",
    "https",
    "irc",
    "rtmp",
    "rtmps",
    "rtsp",
    "sftp",
    "ssh",
    "telnet",
)
_LABEL_63 = "a" * 63
_HOST_253 = f"{_LABEL_63}.{_LABEL_63}.{_LABEL_63}.{'a' * 57}.com"
_HOST_254 = f"{_LABEL_63}.{_LABEL_63}.{_LABEL_63}.{'a' * 58}.com"
# RFC 3986 section 3.2.1: unreserved, sub-delims and ":"
_USERINFO_CHARS = string.ascii_letters + string.digits + "-._~!$&'()*+,;=:"
_VALID_URLS = (
    "http://example.com",
    "https://user:secret@example.com:8080/a/b?c=d#e",
    "ftp://192.0.2.1/file.txt",
    "http://[2001:db8::1]:8080/",
)


# ---------------------------------------------------------------------------- scheme


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("ftps://example.com/resource", id="URL-EP-01-ftps"),
        pytest.param("git://example.com/resource", id="URL-EP-01-git"),
        pytest.param("irc://example.com/resource", id="URL-EP-01-irc"),
        pytest.param("rtmp://example.com/resource", id="URL-EP-01-rtmp"),
        pytest.param("rtmps://example.com/resource", id="URL-EP-01-rtmps"),
        pytest.param("rtsp://example.com/resource", id="URL-EP-01-rtsp"),
        pytest.param("sftp://example.com/resource", id="URL-EP-01-sftp"),
        pytest.param("ssh://example.com/resource", id="URL-EP-01-ssh"),
        pytest.param("telnet://example.com/resource", id="URL-EP-01-telnet"),
        pytest.param("HTTP://EXAMPLE.COM/", id="URL-EP-02-upper"),
        pytest.param("file://example.com/share/readme.txt", id="URL-EP-34"),
    ],
)
def test_returns_true_on_valid_scheme(value: str):
    """Test returns true on allowed scheme, in upper case and on file url with a host."""
    assert url(value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("javascript://example.com/", id="URL-EP-03-javascript"),
        pytest.param("httpx://example.com/", id="URL-EP-03-superstring"),
        pytest.param("://example.com", id="URL-EP-04-empty"),
        pytest.param("1http://example.com", id="URL-EP-04-leading-digit"),
        pytest.param("http:example.com", id="URL-EP-04-no-slashes"),
    ],
)
def test_returns_failed_validation_on_invalid_scheme(value: str):
    """Test returns failed validation on unsupported, malformed or slash-less scheme."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.parametrize(
    "value, scheme",
    [
        pytest.param("ws://example.com/chat", "ws", id="URL-EP-05-ws"),
        pytest.param("git+ssh://example.com/repo.git", "git+ssh", id="URL-EP-05-plus"),
    ],
)
def test_returns_true_on_scheme_accepted_by_custom_validator(value: str, scheme: str):
    """Test returns true on scheme accepted by a custom scheme validator."""
    assert url(value, validate_scheme=lambda candidate: candidate == scheme)


@pytest.mark.parametrize(
    "value, scheme",
    [pytest.param("http://example.com/chat", "ws", id="URL-EP-06")],
)
def test_returns_failed_validation_on_scheme_rejected_by_custom_validator(value: str, scheme: str):
    """Test returns failed validation on default scheme rejected by a custom validator."""
    assert isinstance(
        url(value, validate_scheme=lambda candidate: candidate == scheme), ValidationError
    )


# ------------------------------------------------------------------------- user info


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://@example.com/", id="URL-EP-07-empty"),
        pytest.param("http://user:@example.com/", id="URL-EP-07-empty-password"),
        pytest.param("http://us%40er@example.com/", id="URL-EP-08-user"),
        pytest.param("http://user:p%40ss%2Fword@example.com/", id="URL-EP-08-password"),
    ],
)
def test_returns_true_on_valid_userinfo(value: str):
    """Test returns true on empty or percent-encoded user information."""
    assert url(value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://a@b@example.com/", id="URL-EP-10"),
        pytest.param('http://us"er@example.com/', id="URL-EP-11-quote"),
        pytest.param("http://us\\er@example.com/", id="URL-EP-11-backslash"),
        pytest.param("http://user@", id="URL-EP-12-user"),
        pytest.param("http://user@:8080/", id="URL-EP-12-port"),
    ],
)
def test_returns_failed_validation_on_invalid_userinfo(value: str):
    """Test returns failed validation on malformed user information or a missing host."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-4: characters outside RFC 3986 3.2.1 userinfo are accepted before '@'",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://us<er@example.com/", id="URL-EP-11-less-than"),
        pytest.param("http://us^er@example.com/", id="URL-EP-11-caret"),
        pytest.param('http://user:pa"ss@example.com/', id="URL-EP-11-password-quote"),
    ],
)
def test_returns_failed_validation_on_excluded_userinfo_character(value: str):
    """Test returns failed validation on user information with excluded characters."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-5: percent-encoded userinfo is rejected once it holds two or more colons",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://a:b:c%20d@example.com/", id="URL-EP-09-space"),
        pytest.param("http://a:b:c%C3%A9@example.com/", id="URL-EP-09-utf8"),
    ],
)
def test_returns_true_on_percent_encoded_userinfo_with_colons(value: str):
    """Test returns true on percent-encoded user information with several colons."""
    assert url(value)


# ------------------------------------------------------------------------------ host


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://[::1]", id="URL-EP-13-loopback"),
        pytest.param("http://[::]/", id="URL-EP-13-unspecified"),
        pytest.param("http://user:secret@[2001:db8::1]:8080/", id="URL-EP-13-userinfo-port"),
        pytest.param("http://255.255.255.255/", id="URL-BV-03-on"),
    ],
)
def test_returns_true_on_valid_ip_host(value: str):
    """Test returns true on bracketed IPv6 literal and on the largest IPv4 octets."""
    assert url(value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://::1/", id="URL-EP-14-no-brackets"),
        pytest.param("http://::1]/", id="URL-EP-14-no-opening"),
        pytest.param("http://[::1]x/", id="URL-EP-14-trailing-text"),
        pytest.param("http://[192.0.2.1]/", id="URL-EP-15-ipv4"),
        pytest.param("http://[example.com]/", id="URL-EP-15-name"),
        pytest.param("http://192.0.2.01/", id="URL-EP-16-leading-zero"),
        pytest.param("http://0x7f.0.0.1/", id="URL-EP-16-hex"),
        pytest.param("http://256.0.2.1/", id="URL-BV-03-above-first"),
        pytest.param("http://192.0.2.256/", id="URL-BV-03-above-last"),
        pytest.param("http://[1:2:3:4:5:6:7]/", id="URL-BV-04-below"),
        pytest.param("http://[1:2:3:4:5:6:7:8:9]/", id="URL-BV-04-above"),
        pytest.param("http://[00000::1]/", id="URL-BV-05-above"),
    ],
)
def test_returns_failed_validation_on_invalid_ip_host(value: str):
    """Test returns failed validation on malformed IP literal or IPv4 look-alike."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-6: any text after '%' inside an IPv6 literal is accepted as a zone",
)
@pytest.mark.parametrize("value", [pytest.param("http://[::1%<x>]/", id="URL-EP-15-zone")])
def test_returns_failed_validation_on_excluded_character_in_ip_literal(value: str):
    """Test returns failed validation on IP literal carrying excluded characters."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http:\\\\example.com", id="URL-EP-17-for-slashes"),
        pytest.param("http://example.com\\path", id="URL-EP-17-before-path"),
    ],
)
def test_returns_failed_validation_on_backslash_delimiter(value: str):
    """Test returns failed validation on backslash used in place of a slash."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.parametrize(
    "host",
    [
        pytest.param(f"{_LABEL_63}.com", id="URL-BV-06-on"),
        pytest.param(_HOST_253, id="URL-BV-07-on"),
    ],
)
def test_returns_true_on_host_at_length_limit(host: str):
    """Test returns true on host whose label or total length sits on the DNS limit."""
    assert url(f"http://{host}/")


@pytest.mark.parametrize(
    "host",
    [
        pytest.param(f"{_LABEL_63}a.com", id="URL-BV-06-above"),
        pytest.param(_HOST_254, id="URL-BV-07-above"),
        pytest.param(f"{_LABEL_63}a", id="URL-BV-08-above"),
    ],
)
def test_returns_failed_validation_on_host_over_length_limit(host: str):
    """Test returns failed validation on host one character over a DNS length limit."""
    assert isinstance(url(f"http://{host}/", simple_host=True), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-8: simple host label of 62-63 characters is rejected, RFC 1035 allows 63",
)
@pytest.mark.parametrize("host", [pytest.param(_LABEL_63, id="URL-BV-08-on")])
def test_returns_true_on_simple_host_at_label_length_limit(host: str):
    """Test returns true on single-label host of exactly 63 characters."""
    assert url(f"http://{host}/", simple_host=True)


# ------------------------------------------------------------------------------ port


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com:1/", id="URL-BV-01-on"),
        pytest.param("http://example.com:65535/", id="URL-BV-02-on"),
        pytest.param("http://[2001:db8::1]:65535/", id="URL-BV-02-on-ipv6"),
        pytest.param("http://example.com:8080?key=value", id="URL-EP-21-query"),
        pytest.param("http://example.com:8080#top", id="URL-EP-21-fragment"),
    ],
)
def test_returns_true_on_valid_port(value: str):
    """Test returns true on port at the edge of its range or ending the authority."""
    assert url(value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com:65536/", id="URL-BV-02-above"),
        pytest.param("http://[2001:db8::1]:65536/", id="URL-BV-02-above-ipv6"),
        pytest.param("http://example.com:http/", id="URL-EP-18-letters"),
        pytest.param("http://example.com:-80/", id="URL-EP-18-sign"),
        pytest.param("http://example.com:８０/", id="URL-EP-18-fullwidth-digits"),
        pytest.param("http://example.com:80:80/", id="URL-EP-19"),
    ],
)
def test_returns_failed_validation_on_invalid_port(value: str):
    """Test returns failed validation on port out of range or not made of digits."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-1: empty port is rejected, RFC 3986 3.2.3 defines port as *DIGIT",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com:/", id="URL-EP-20-domain"),
        pytest.param("http://[2001:db8::1]:/", id="URL-EP-20-ipv6"),
    ],
)
def test_returns_true_on_empty_port(value: str):
    """Test returns true on empty port, an example of RFC 3986 section 6.2.3."""
    assert url(value)


# ---------------------------------------------------------- path, query and fragment


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com/-._~", id="URL-EP-22-unreserved"),
        pytest.param("http://example.com/!$&'()*+,;=", id="URL-EP-22-sub-delims"),
        pytest.param("http://example.com/a:b@c//d", id="URL-EP-22-colon-at-empty-segment"),
        pytest.param("http://example.com/a%2Fb%20c", id="URL-EP-23-upper-hex"),
        pytest.param("http://example.com/%e4%b8%ad", id="URL-EP-23-lower-hex"),
    ],
)
def test_returns_true_on_valid_path(value: str):
    """Test returns true on path made of pchar and percent-encoded octets."""
    assert url(value)


@pytest.mark.parametrize(
    "char",
    [
        pytest.param('"', id="quote"),
        pytest.param("<", id="less-than"),
        pytest.param("\\", id="backslash"),
        pytest.param("^", id="caret"),
        pytest.param("[", id="bracket"),
    ],
)
@pytest.mark.parametrize(
    "template",
    [
        pytest.param("http://example.com/a{char}b", id="URL-EP-25"),
        pytest.param("http://example.com/#a{char}b", id="URL-EP-31"),
    ],
)
def test_returns_failed_validation_on_excluded_character(char: str, template: str):
    """Test returns failed validation on excluded character in path or fragment."""
    assert isinstance(url(template.replace("{char}", char)), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-2: '%' not followed by two hex digits is accepted, see RFC 3986 2.1",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com/%zz", id="URL-EP-24-path-not-hex"),
        pytest.param("http://example.com/100%", id="URL-EP-24-path-truncated"),
        pytest.param("http://example.com/?a=%zz", id="URL-EP-24-query"),
        pytest.param("http://example.com/#%zz", id="URL-EP-24-fragment"),
    ],
)
def test_returns_failed_validation_on_malformed_percent_encoding(value: str):
    """Test returns failed validation on percent sign without two hex digits."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com/?a=1&b=2", id="URL-EP-26-ampersand"),
        pytest.param("http://example.com/?a=1;b=2", id="URL-EP-26-semicolon"),
        pytest.param("http://example.com/?a=", id="URL-EP-26-empty-value"),
        pytest.param("http://example.com/?a=/b?c=d", id="URL-EP-26-slash-question"),
        pytest.param("http://example.com/?", id="URL-EP-27-query"),
    ],
)
def test_returns_true_on_valid_query(value: str):
    """Test returns true on well-formed or empty query under strict parsing."""
    assert url(value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com/?flag", id="URL-EP-28-bare-key"),
        pytest.param("http://example.com/?a=1&flag", id="URL-EP-28-after-ampersand"),
        pytest.param("http://example.com/?a=1;flag", id="URL-EP-28-after-semicolon"),
    ],
)
def test_strict_query_decides_on_field_without_equals_sign(value: str):
    """Test query field without an equals sign fails only under strict parsing."""
    assert url(value, strict_query=False)
    assert isinstance(url(value, strict_query=True), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-3: characters outside RFC 3986 3.4 query are accepted after '?'",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com/?a=<b>", id="URL-EP-29-angle-brackets"),
        pytest.param('http://example.com/?a="b"', id="URL-EP-29-quotes"),
    ],
)
def test_returns_failed_validation_on_excluded_query_character(value: str):
    """Test returns failed validation on query with excluded characters."""
    assert isinstance(url(value), ValidationError)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("http://example.com#top", id="URL-EP-30-no-path"),
        pytest.param("http://example.com/#a/b?c", id="URL-EP-30-slash-question"),
        pytest.param("http://example.com/#-._~:@!$&'()*+,;=", id="URL-EP-30-punctuation"),
        pytest.param("http://example.com/#", id="URL-EP-27-fragment"),
    ],
)
def test_returns_true_on_valid_fragment(value: str):
    """Test returns true on fragment made of the characters RFC 3986 allows, or empty."""
    assert url(value)


# ------------------------------------------------------------ whitespace and empty


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(" http://example.com", id="URL-EP-32-leading-space"),
        pytest.param("http://example.com ", id="URL-EP-32-trailing-space"),
        pytest.param("http://example.com\n", id="URL-EP-32-trailing-newline"),
        pytest.param("http://us er@example.com/", id="URL-EP-32-userinfo"),
        pytest.param("", id="URL-EP-33"),
    ],
)
def test_returns_failed_validation_on_empty_or_whitespace_value(value: str):
    """Test returns failed validation on empty string and on unencoded whitespace."""
    assert isinstance(url(value), ValidationError)


# ----------------------------------------------------------------------- file scheme


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-9: file url without a path is accepted, RFC 8089 2 needs path-absolute",
)
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("file:", id="URL-EP-35-scheme-only"),
        pytest.param("file://", id="URL-EP-35-empty-authority"),
    ],
)
def test_returns_failed_validation_on_file_url_without_path(value: str):
    """Test returns failed validation on file url that names no path."""
    assert isinstance(url(value), ValidationError)


# ----------------------------------------------------------------- flag interactions


@pytest.mark.parametrize(
    "value, flags",
    [
        pytest.param("http://localhost", {"simple_host": True}, id="URL-DT-01-on"),
        pytest.param("http://localhost:8000/", {"simple_host": True}, id="URL-DT-01-on-port"),
        pytest.param("http://192.0.2.1/", {"skip_ipv6_addr": True}, id="URL-DT-04"),
        pytest.param("http://[2001:db8::1]/", {"skip_ipv4_addr": True}, id="URL-DT-06"),
        pytest.param(
            "http://example.com/", {"skip_ipv4_addr": True, "skip_ipv6_addr": True}, id="URL-DT-07"
        ),
        pytest.param(
            "http://user:secret@example.com/a:b", {"may_have_port": False}, id="URL-DT-09-colons"
        ),
        pytest.param("http://[2001:db8::1]/", {"may_have_port": False}, id="URL-DT-09-ipv6"),
        pytest.param("http://8.8.8.8/", {"private": False}, id="URL-DT-10-off"),
        pytest.param("http://example.com/", {"private": True}, id="URL-DT-11-on"),
        pytest.param("http://example.com/", {"private": False}, id="URL-DT-11-off"),
        pytest.param("http://example.com./", {"rfc_1034": True}, id="URL-DT-13-domain"),
        pytest.param("http://example.com.:8080/", {"rfc_1034": True}, id="URL-DT-13-port"),
        pytest.param(
            "http://localhost./", {"rfc_1034": True, "simple_host": True}, id="URL-DT-13-simple"
        ),
        pytest.param("http://_sip._tcp.example.com/", {"rfc_2782": True}, id="URL-DT-15-on"),
        pytest.param("http://192.0.2.1/", {"consider_tld": True}, id="URL-DT-16"),
        pytest.param("http://example.ORG/", {"consider_tld": True}, id="URL-DT-17"),
    ],
)
def test_returns_true_on_flag_combination(value: str, flags: Dict[str, Any]):
    """Test returns true on host kind that the given flags allow."""
    assert url(value, **flags)


@pytest.mark.parametrize(
    "value, flags",
    [
        pytest.param("http://localhost", {}, id="URL-DT-01-off"),
        pytest.param("http://-myhost/", {"simple_host": True}, id="URL-DT-02-leading-hyphen"),
        pytest.param("http://my_host/", {"simple_host": True}, id="URL-DT-02-underscore"),
        pytest.param("http://192.0.2.1/", {"skip_ipv4_addr": True}, id="URL-DT-03"),
        pytest.param("http://[2001:db8::1]/", {"skip_ipv6_addr": True}, id="URL-DT-05"),
        pytest.param("http://[2001:db8::1]:8080/", {"skip_ipv6_addr": True}, id="URL-DT-05-port"),
        pytest.param("http://example.com:8080/", {"may_have_port": False}, id="URL-DT-08-domain"),
        pytest.param("http://[2001:db8::1]:8080/", {"may_have_port": False}, id="URL-DT-08-ipv6"),
        pytest.param("http://8.8.8.8/", {"private": True}, id="URL-DT-10-on"),
        pytest.param("http://example.com../", {"rfc_1034": True}, id="URL-DT-14-two-dots"),
        pytest.param("http://localhost./", {"simple_host": True}, id="URL-DT-14-simple"),
        pytest.param("http://_sip._tcp.example.com/", {}, id="URL-DT-15-off"),
        pytest.param("http://example.com/?a=1 2", {"strict_query": False}, id="URL-EP-32-lenient"),
    ],
)
def test_returns_failed_validation_on_flag_combination(value: str, flags: Dict[str, Any]):
    """Test returns failed validation on host kind that the given flags forbid."""
    assert isinstance(url(value, **flags), ValidationError)


@pytest.mark.parametrize(
    "address, is_private",
    [
        pytest.param("172.15.255.255", False, id="URL-BV-09-below"),
        pytest.param("172.16.0.0", True, id="URL-BV-09-first"),
        pytest.param("172.31.255.255", True, id="URL-BV-09-last"),
        pytest.param("172.32.0.0", False, id="URL-BV-09-above"),
    ],
)
def test_private_flag_flips_at_rfc_1918_block_edge(address: str, is_private: bool):
    """Test private flag changes its verdict exactly at the edges of 172.16.0.0/12."""
    assert url(f"http://{address}/", private=is_private)
    assert isinstance(url(f"http://{address}/", private=not is_private), ValidationError)


@pytest.mark.xfail(
    strict=True,
    reason="BUG-URL-7: private flag is ignored when the embedded address is an IPv6 literal",
)
@pytest.mark.parametrize(
    "value, private",
    [
        pytest.param("http://[::1]/", False, id="URL-DT-12-loopback"),
        pytest.param("http://[2001:4860:4860::8888]/", True, id="URL-DT-12-global"),
    ],
)
def test_returns_failed_validation_on_ipv6_host_against_private_flag(value: str, private: bool):
    """Test returns failed validation on IPv6 host that contradicts the private flag."""
    assert isinstance(url(value, private=private), ValidationError)


# ------------------------------------------------------------------ property-based


@given(port=st.one_of(st.integers(1, 65535), st.integers(65536, 10**7)))
@settings(max_examples=200)
def test_property_port_is_valid_only_within_sixteen_bits(port: int):
    """Test port is accepted exactly when it lies in 1..65535 (URL-PB-01)."""
    for host in ("example.com", "192.0.2.1", "[2001:db8::1]"):
        assert (url(f"http://{host}:{port}/") is True) == (port <= 65535)


@given(address=st.ip_addresses(v=4))
@settings(max_examples=200)
def test_property_every_ipv4_address_is_a_valid_host(address: IPv4Address):
    """Test every dotted quad is a valid host unless IPv4 is skipped (URL-PB-02)."""
    assert url(f"http://{address}/")
    assert isinstance(url(f"http://{address}/", skip_ipv4_addr=True), ValidationError)


@given(address=st.ip_addresses(v=6))
@settings(max_examples=200)
def test_property_ipv6_address_is_a_valid_host_only_in_brackets(address: IPv6Address):
    """Test every IPv6 address is a valid host only as an IP literal (URL-PB-03)."""
    assert url(f"http://[{address}]/")
    assert url(f"http://[{address.exploded}]:8080/")
    assert isinstance(url(f"http://{address}/"), ValidationError)
    assert isinstance(url(f"http://[{address}]/", skip_ipv6_addr=True), ValidationError)


@given(
    address=st.one_of(
        st.ip_addresses(network="10.0.0.0/8"),
        st.ip_addresses(network="172.16.0.0/12"),
        st.ip_addresses(network="192.168.0.0/16"),
    )
)
@settings(max_examples=200)
def test_property_rfc_1918_address_is_private(address: IPv4Address):
    """Test every address of the three RFC 1918 blocks counts as private (URL-PB-04)."""
    assert url(f"http://{address}/", private=True)
    assert isinstance(url(f"http://{address}/", private=False), ValidationError)


@given(address=st.ip_addresses(v=4).filter(lambda ip: ip.is_global and not ip.is_multicast))
@settings(max_examples=200)
def test_property_global_unicast_address_is_public(address: IPv4Address):
    """Test every globally routable unicast IPv4 address counts as public (URL-PB-05)."""
    assert url(f"http://{address}/", private=False)
    assert isinstance(url(f"http://{address}/", private=True), ValidationError)


@given(segments=st.lists(st.text(max_size=12), min_size=1, max_size=4))
@settings(max_examples=200)
def test_property_percent_encoded_path_is_valid(segments: List[str]):
    """Test any text percent-encoded by the standard library is a valid path (URL-PB-06)."""
    path = "/".join(quote(segment, safe="") for segment in segments)
    assert url(f"http://example.com/{path}")


@given(fields=st.dictionaries(st.text(max_size=8), st.text(max_size=8), min_size=1, max_size=4))
@settings(max_examples=200)
def test_property_urlencoded_query_is_valid(fields: Dict[str, str]):
    """Test any form data encoded by the standard library is a valid query (URL-PB-07)."""
    query = urlencode(fields)
    assert url(f"http://example.com/?{query}")
    assert url(f"http://example.com/?{query}", strict_query=False)


@given(userinfo=st.text(alphabet=_USERINFO_CHARS, max_size=30))
@settings(max_examples=200)
def test_property_userinfo_of_allowed_characters_is_valid(userinfo: str):
    """Test user information of unreserved, sub-delims and colons is valid (URL-PB-08)."""
    assert url(f"http://{userinfo}@example.com/")


@given(data=st.data())
@settings(max_examples=200)
def test_property_whitespace_anywhere_invalidates_url(data: st.DataObject):
    """Test a valid url turns invalid once whitespace is inserted anywhere (URL-PB-09)."""
    value = data.draw(st.sampled_from(_VALID_URLS))
    index = data.draw(st.integers(min_value=0, max_value=len(value)))
    blank = data.draw(st.sampled_from(" \t\n\r\x0b\x0c"))
    assert url(value)
    assert isinstance(url(value[:index] + blank + value[index:]), ValidationError)


@given(data=st.data())
@settings(max_examples=200)
def test_property_scheme_is_case_insensitive(data: st.DataObject):
    """Test an allowed scheme stays valid in any mix of letter case (URL-PB-10)."""
    scheme = data.draw(st.sampled_from(_ALLOWED_SCHEMES))
    mask = data.draw(st.lists(st.booleans(), min_size=len(scheme), max_size=len(scheme)))
    cased = "".join(char.upper() if upper else char for char, upper in zip(scheme, mask))
    assert url(f"{cased}://example.com/")
