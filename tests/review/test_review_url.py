"""Follow-up tests for `url` from the independent review (docs/review/).

Not part of either track of the comparison; see tests/review/test_review_domain.py.
"""

# local
from validators import url


def test_returns_true_on_percent_encoded_non_ascii_user_name():
    """Test returns true on a user name whose non-ASCII character is percent-encoded.

    RFC 3986 3.2.1: `userinfo = *( unreserved / pct-encoded / sub-delims / ":" )`, so the
    URL is valid as written, with any number of colons. Mutant url:20.1.
    """
    assert url("http://%C4%81:b:c@example.com")
