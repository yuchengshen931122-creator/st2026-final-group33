"""Follow-up tests for `domain` from the independent review (docs/review/).

These tests are not part of either track of the comparison. The second review found
inputs that conform to the specification and tell a surviving mutant from the original,
although the triage had filed the mutant under "outside the specification" or the only
test for it had been rejected. The tests were written afterwards, by the AI assistant,
with the mutant in view; the report counts them separately.
"""

# external
import pytest

# local
from validators import ValidationError, domain
from validators.domain import _IanaTLD


def test_returns_true_on_numeric_label_below_upper_case_tld():
    """Test returns true on an all-numeric label below a top level domain in capitals.

    RFC 1123 2.1 lets a label be entirely numeric as long as the highest-level label is
    alphabetic; RFC 1035 2.3.1 attaches no significance to case. Mutant domain:101.0.
    """
    assert domain("123.XXX")
    assert domain("123.XXX", consider_tld=True)


def test_returns_true_on_upper_case_ascii_label_next_to_u_label():
    """Test returns true on an ASCII label in capitals beside a lower-case U-label.

    Case is not significant in an ASCII label (RFC 4343 2), and `bücher` is a valid
    U-label under IDNA 2003 and IDNA 2008 alike. Mutant domain:54.1.
    """
    assert domain("EXAMPLE.bücher.de")


@pytest.fixture
def tld_cache_enabled(monkeypatch: pytest.MonkeyPatch):
    """Switch on the cache of the IANA list for one test, starting from an empty cache."""
    monkeypatch.setenv("PYVLD_CACHE_TLD", "True")
    monkeypatch.setattr(_IanaTLD, "_full_cache", None)


@pytest.mark.usefixtures("tld_cache_enabled")
def test_returns_same_verdict_with_cached_tld_list():
    """Test the cache of the IANA list changes no verdict, on the first call or later.

    `consider_tld` restricts a domain "to TLDs allowed by IANA"; how the list is read
    must not matter. `museum` is on the list and outside the built-in short list.
    Mutants domain:36.0 and domain:39.0.
    """
    for _ in range(2):
        assert domain("example.museum", consider_tld=True)
        assert isinstance(domain("example.zzzz", consider_tld=True), ValidationError)
    assert domain("example.com", consider_tld=True)
