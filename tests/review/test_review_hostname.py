"""Follow-up tests for `hostname` from the independent review (docs/review/).

Not part of either track of the comparison; see tests/review/test_review_domain.py.
"""

# external
import pytest

# local
from validators import ValidationError, hostname


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("[X::1]:80", id="RV-HN-01-leading"),
        pytest.param("[2001:db8::X]:80", id="RV-HN-02-trailing"),
    ],
)
def test_returns_failed_validation_on_non_hex_character_in_ipv6_literal(value: str):
    """Test returns failed validation on a bracketed host that is not an IPv6 address.

    RFC 3986 3.2.2: `IP-literal = "[" ( IPv6address / IPvFuture ) "]"`, and a group of an
    IPv6 address is `1*4HEXDIG`. Mutants hostname:40.0 and hostname:40.1.
    """
    assert isinstance(hostname(value), ValidationError)
