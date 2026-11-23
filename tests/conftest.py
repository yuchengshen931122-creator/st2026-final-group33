"""Shared pytest configuration for the Group33 tests."""

# external
from hypothesis import settings

# Property tests must give the same verdict on every run: a mutation score that
# depends on which random examples were drawn cannot be reproduced.
settings.register_profile("g33", derandomize=True, database=None, deadline=None, print_blob=False)
settings.load_profile("g33")
