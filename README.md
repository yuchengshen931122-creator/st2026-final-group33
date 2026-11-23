# Mutation-Guided LLM Test Generation for `validators`

NYCU Software Testing (Fall 2026) final project · **Group33**: 沈昱成 (leader), 謝宜宸, 曾彥熹
Category 1 – Open Source Testing Contribution, with the AI-Assisted Software Testing theme.

We measure the test suite of [python-validators/validators](https://github.com/python-validators/validators)
with mutation testing and add tests to its highest-risk modules in two ways: tests
designed from the specification (equivalence partitioning, boundary value analysis), and
tests written by a language model for the mutants that survive.

The library under test is the git submodule `target/validators`, pinned at upstream commit
`22786cc`. The plan is in [`docs/proposal/`](docs/proposal/Group33_proposal.pdf) and in the
issues of this repository.

```bash
git clone --recurse-submodules <this repository>
pip install -r requirements.txt
```
