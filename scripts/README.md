# scripts/

This directory contains auxiliary scripts for running examples, generating UI
metadata, and exercising the dsm2cli pipeline from the command line.

These scripts are intended for developers, reviewers, and researchers who want
to inspect or reproduce artifact behavior without using the Web UI. They are not
part of the stable public API contract. The stable contract is defined by the
request/response schemas under `dsm2cli/schemas.py` and by the Web API.

## Script overview

| Script | Purpose | Main input | Main output |
|---|---|---|---|
| `run_llm_example.py` | Runs the full dsm2cli pipeline using real LLM providers. Supports single-request and batch execution. | JSON example/request file or `--batch-dsm-dir` | JSON response on stdout and optional logs under `logs/` |
| `run_stub_example.py` | Runs the pipeline with deterministic stub translator and judge components. Useful for offline contract validation. | JSON example/request file | JSON response on stdout |
| `build_ui_catalog.py` | Builds `examples/catalog.json` from example folders used by the Web UI. | Files under `examples/vendors/`, `examples/dsms/`, `examples/llm_profiles/`, and `examples/pipelines/` | `examples/catalog.json` |

## `run_llm_example.py`

Runs the translation-and-assessment pipeline with real LLM providers.

Typical single-request usage:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json
```

The script expects the request/example JSON to contain at least:

```json
{
  "device": {},
  "dsm": {}
}
```

Model configuration can be provided in the input file or overridden through CLI
arguments.

Common options:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json \
  --translator-provider openai \
  --translator-model gpt-5 \
  --judge-provider deepseek \
  --judge-model deepseek-chat \
  --judges 3
```

Batch execution:

```bash
python -m scripts.run_llm_example \
  --batch-dsm-dir examples/requests \
  --translator-provider openai \
  --translator-model gpt-5 \
  --judge-provider deepseek \
  --judge-model deepseek-chat \
  --judges 3
```

Optional profile and pipeline presets:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json \
  --pipeline examples/pipelines/default.json \
  --translator-profile examples/llm_profiles/openai.json \
  --judge-profile examples/llm_profiles/deepseek.json
```

Logging behavior:

- logs are enabled by default unless `DSM2CLI_DISABLE_LOGS` is set to a truthy value;
- the default log directory is `logs/`;
- `--no-logs` disables logs for the current run;
- `--log-dir <path>` overrides the output directory.

Examples:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json --no-logs
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json --log-dir /tmp/dsm2cli-logs
```

Environment variables are loaded from `.env` through `python-dotenv`. Provider
credentials and base URLs follow the configuration documented in the main
repository README.

## `run_stub_example.py`

Runs the same core pipeline using deterministic stub components:

- `StubTranslator`;
- `StubJudge`.

This script does not call external LLM providers and does not require provider
credentials.

Usage:

```bash
python -m scripts.run_stub_example examples/requests/cisco_uc1_baseline.json
```

Expected output:

- a complete JSON response following the dsm2cli response schema;
- deterministic translation and judging artifacts suitable for contract checks.

This script is useful for:

- validating local installation;
- checking JSON serialization;
- exercising the pipeline without API keys;
- demonstrating the response structure offline.

## `build_ui_catalog.py`

Builds the catalog consumed by the Web UI from files available under `examples/`.

Usage:

```bash
python -m scripts.build_ui_catalog
```

The script scans:

```text
examples/vendors/
examples/dsms/
examples/llm_profiles/
examples/pipelines/
```

and writes:

```text
examples/catalog.json
```

This catalog helps the Web UI list available vendors, DSMs, LLM profiles, and
pipeline presets.

## Notes for researchers and reviewers

- Scripts may call external LLM providers, depending on the selected command.
- Real LLM executions may consume provider credits and depend on network
  availability.
- Stub execution is the safest option for offline validation.
- Experiment-specific scripts are documented separately under
  `experiments/sbrc2026_sf/`.
- The scripts are auxiliary entry points. They should not be treated as a
  long-term stable API.
