"""Follow-up tests for `email` from the independent review (docs/review/).

Not part of either track of the comparison; see tests/review/test_review_domain.py.
"""

# local
from validators import ValidationError, email


def test_returns_failed_validation_on_non_hex_character_in_ipv6_literal():
    """Test returns failed validation on an address literal that is not an IPv6 address.

    `X` is not a hexadecimal digit, so the text between the brackets is no IPv6 address,
    with or without the `IPv6:` tag of RFC 5321 4.1.3. This is the second assertion of
    the LLM test for mutant email:70.1, whose first assertion was rejected in review.
    """
    assert isinstance(email("user@[2001:db8::X]", ipv6_address=True), ValidationError)
    assert isinstance(email("user@[IPv6:2001:db8::X]", ipv6_address=True), ValidationError)
