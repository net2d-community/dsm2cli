# tests/

This directory contains automated tests for the dsm2cli artifact.

The tests focus on response contracts, error normalization, CLI normalization,
and JSON serialization. They are intended to support maintainability and prevent
regressions in the public request/response structures used by the Python API,
Web API, command-line helpers, and experiment workflows.

## Running the tests

From the repository root, run:

```bash
python -m pytest
```

Expected result in the current artifact version:

```text
3 passed
```

## Test overview

| Test file | Purpose |
|---|---|
| `test_cli_normalization.py` | Validates normalization of generated CLI lines, including whitespace cleanup and removal of empty lines. |
| `test_error_contract.py` | Validates that translation-stage errors are consolidated into the structured response contract and remain JSON-serializable. |
| `test_json_contract.py` | Validates that a full dsm2cli response generated with deterministic stubs can be serialized as JSON. |
| `conftest.py` | Shared pytest configuration and local import setup for the test suite. |

## Scope of the tests

The current tests are intentionally lightweight and focus on the internal contract
of the artifact.

They verify that:

- generated CLI lines are normalized consistently;
- structured errors follow the public schema;
- responses produced by the pipeline can be serialized as JSON;
- deterministic stub components can exercise the pipeline without external LLM
  providers.

The tests do not aim to validate:

- real network device execution;
- formal verification of generated CLI;
- provider-side LLM quality;
- full reproduction of the experimental matrix;
- latency, token usage, or cost measurements.

Those aspects are covered by the artifact documentation and by the reproducibility
workflow under `experiments/sbrc2026_sf/`.

## External providers

The default tests should not require live LLM provider credentials. Tests that
depend on external APIs should be clearly separated, skipped by default when
credentials are unavailable, or placed under a dedicated integration-test workflow.

This separation keeps the test suite fast, deterministic, and suitable for
reviewers or researchers who want to validate the artifact structure without
consuming provider credits.

## Relationship with stub components

The test suite may use deterministic components such as:

- `StubTranslator`;
- `StubJudge`.

These components do not replace real LLM-based translation or independent
semantic assessment. They provide predictable outputs so that response schemas,
aggregation paths, and JSON serialization can be validated offline.

## Relationship with experiments

The tests in this directory are not the same as the experimental evaluation from
the paper.

For reproducing the main experimental claims, use the workflow documented in:

```text
experiments/sbrc2026_sf/README.md
```

The test suite is meant to protect the software contract. The experiment workflow
is meant to reproduce the artifact claims and generated tables.
