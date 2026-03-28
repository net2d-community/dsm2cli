# Dsm2CliResponseV2 Contract

## 1. Scope

This document specifies the `Dsm2CliResponseV2` contract returned by the `POST /v2/translate` endpoint.

The goal of this version is to provide a response shape better suited for semantic benchmarking, reproducible analysis, and structured inspection of translation and judging artifacts, while preserving the original role of `dsm2cli` as a translation-and-verification service.

This contract is intentionally limited to execution-native information. It does **not** embed benchmark campaign metadata such as benchmark identifiers, rounds, repetitions, or use-case labels from external experimental suites.

## 2. Design Principles

The `Dsm2CliResponseV2` contract follows these principles:

1. **Execution-centered response**  
   The response contains only information natively produced by a single `dsm2cli` execution.

2. **No benchmark orchestration semantics**  
   Concepts such as campaign identifiers, round numbers, or benchmark matrices belong to external suites, not to `dsm2cli`.

3. **Canonical judge data**  
   Judge outputs are canonically represented under `judging.votes`.

4. **Preserved traceability**  
   Per-judge `evidence_map` remains part of the response and is not removed in favor of summary-only fields.

5. **Benchmark-friendly summary**  
   The `summary` block exposes aggregated fields required for analysis, such as `final_outcome`, `semantic_failure_set`, and `pipeline_error_type`.

6. **Additive evolution from v1**  
   Version 2 is a new response contract. It does not replace the legacy v1 contract, which remains available through `/v1/translate`.

## 3. Top-Level Structure

A valid `Dsm2CliResponseV2` response has the following top-level fields:

- `schema_version`
- `run`
- `translation`
- `judging`
- `summary`
- `telemetry`
- `artifacts`

Example shape:

```json
{
  "schema_version": "2.0",
  "run": {},
  "translation": {},
  "judging": {},
  "summary": {},
  "telemetry": {},
  "artifacts": {}
}
```

## 4. Field Specification

### 4.1 `schema_version`

String identifying the response contract version.

#### Type
`string`

#### Required
Yes

#### Allowed values
- `"2.0"`

---

### 4.2 `run`

Execution-native metadata produced by the service.

#### Fields

##### `run.run_id`
Unique identifier for the logical execution produced by `dsm2cli`.

- Type: `string`
- Required: Yes

##### `run.request_id`
Identifier for the API request associated with the execution.

- Type: `string`
- Required: Yes

For the initial implementation, `request_id` and `run_id` may be equal.

##### `run.api_version`
API version that produced the response.

- Type: `string`
- Required: Yes
- Allowed values:
  - `"v2"`

##### `run.timestamp_start`
Execution start timestamp in UTC ISO 8601 format.

- Type: `string`
- Required: Yes

##### `run.timestamp_end`
Execution end timestamp in UTC ISO 8601 format.

- Type: `string`
- Required: Yes

##### `run.translator_model`
Identifier of the translator model used in the execution.

- Type: `string`
- Required: Yes

##### `run.judge_models`
List of judge model identifiers used in the execution.

- Type: `array[string]`
- Required: Yes

---

### 4.3 `translation`

Translator output and normalization-related fields.

#### Fields

##### `translation.status`
Status of the translation stage.

- Type: `string`
- Required: Yes
- Allowed values:
  - `"success"`
  - `"failed"`

##### `translation.cli_lines`
CLI output represented as a list of lines.

- Type: `array[string]`
- Required: Yes

If translation fails before a valid CLI is produced, this field should be an empty list.

##### `translation.raw_text`
Raw text returned by the translator model before normalization or parsing.

- Type: `string | null`
- Required: No, but recommended

##### `translation.normalization_version`
Version identifier of the CLI normalization procedure used to produce `normalized_cli_lines`.

- Type: `string`
- Required: Yes when `normalized_cli_lines` is present
- Initial value:
  - `"v1"`

##### `translation.normalized_cli_lines`
CLI lines after applying the response normalizer.

- Type: `array[string]`
- Required: No, but recommended

#### Normalization semantics (`normalization_version = "v1"`)

Normalization v1 is defined as follows:

1. remove `None` entries;
2. convert each line to string if needed by the internal implementation;
3. apply `strip()` to each line;
4. remove lines that become empty after trimming;
5. preserve the original line order;
6. preserve capitalization;
7. preserve internal spacing, except for the trimming at both ends;
8. do not reorder commands;
9. do not canonicalize vendor syntax;
10. do not expand aliases;
11. do not infer omitted commands.

Normalization exists only to remove trivial formatting noise. It must not change the semantic content of the generated CLI.

---

### 4.4 `judging`

Canonical judge data.

#### Fields

##### `judging.total_judges`
Total number of judges used in the execution.

- Type: `integer`
- Required: Yes

##### `judging.favorable_votes`
Number of judge votes whose verdict is `correct`.

- Type: `integer`
- Required: Yes

##### `judging.votes`
Canonical list of per-judge outputs.

- Type: `array[JudgeVoteV2]`
- Required: Yes

If the translation stage fails before judging, this field should be an empty list.

#### `JudgeVoteV2`

Each element of `judging.votes` has the following fields:

##### `judge_model`
Judge model identifier.

- Type: `string`
- Required: Yes

##### `verdict`
Semantic verdict produced by the judge.

- Type: `string`
- Required: Yes
- Allowed values:
  - `"correct"`
  - `"incorrect"`

##### `semantic_failure_set`
Set of semantic failure categories identified by the judge.

- Type: `array[string]`
- Required: Yes

Allowed values:
- `"omission"`
- `"divergence"`
- `"structural"`

This field should be empty when `verdict = "correct"`.

##### `semantic_primary_category`
Primary semantic failure category for the vote, when applicable.

- Type: `string | null`
- Required: No

Allowed values:
- `"omission"`
- `"divergence"`
- `"structural"`

Recommended precedence:
- `structural > divergence > omission`

This field should be `null` when `verdict = "correct"`.

##### `evidence_map`
Structured traceability evidence produced by the judge.

- Type: `array[object]`
- Required: Yes

The exact shape of each evidence entry may evolve independently, but it should preserve the semantics of the current judge evidence representation, including DSM references and CLI references whenever available.

Example:

```json
[
  {
    "dsm_path": "dsm.interface.enabled",
    "status": "missing",
    "cli_lines": []
  }
]
```

---

### 4.5 `summary`

Aggregated execution outcome for benchmark-friendly analysis.

#### Fields

##### `summary.final_verdict`
Final semantic verdict after vote aggregation.

- Type: `string | null`
- Required: Yes

Allowed values:
- `"correct"`
- `"incorrect"`
- `null`

This field is `null` when the execution fails before judging.

##### `summary.final_outcome`
Final top-level execution outcome.

- Type: `string`
- Required: Yes

Allowed values:
- `"correct"`
- `"semantic_incorrect"`
- `"pipeline_error"`

##### `summary.semantic_failure_set`
Union of semantic failure categories found across incorrect judge votes.

- Type: `array[string]`
- Required: Yes

Allowed values:
- `"omission"`
- `"divergence"`
- `"structural"`

##### `summary.semantic_primary_category`
Primary semantic category aggregated for the execution.

- Type: `string | null`
- Required: Yes

Allowed values:
- `"omission"`
- `"divergence"`
- `"structural"`
- `null`

This field is `null` when the execution is `correct` or `pipeline_error`.

##### `summary.pipeline_error`
Whether the execution failed due to a technical pipeline problem.

- Type: `boolean`
- Required: Yes

##### `summary.pipeline_error_type`
Aggregated technical error type when `pipeline_error = true`.

- Type: `string | null`
- Required: Yes

Allowed values:
- `"timeout"`
- `"provider_error"`
- `"invalid_output"`
- `"parsing_failure"`
- `"empty_response"`
- `null`

##### `summary.majority_threshold`
Minimum number of favorable votes required for a correct final verdict.

- Type: `integer`
- Required: Yes

##### `summary.judge_agreement_profile`
Simple aggregated vote counts.

- Type: `object | null`
- Required: Yes

Example:

```json
{
  "correct_votes": 2,
  "incorrect_votes": 1
}
```

This field is `null` when the execution does not reach the judging stage.

---

### 4.6 `telemetry`

Execution telemetry for translator and judges.

#### Fields

##### `telemetry.translator_latency_ms`
Latency of the translation stage, in milliseconds.

- Type: `integer | null`
- Required: Yes

##### `telemetry.judges_latency_ms`
Per-judge latency map, in milliseconds.

- Type: `object`
- Required: Yes

Example:

```json
{
  "gpt-5.4-mini": 3120,
  "gemini-2.5-flash-lite": 2711,
  "claude-haiku-4-5": 2894
}
```

##### `telemetry.total_latency_ms`
Total execution latency, in milliseconds.

- Type: `integer | null`
- Required: Yes

##### `telemetry.tokens`
Token usage information.

- Type: `object`
- Required: Yes

Recommended shape:

```json
{
  "translator": {
    "prompt_tokens": 812,
    "completion_tokens": 94,
    "total_tokens": 906
  },
  "judges": {
    "gpt-5.4-mini": {
      "prompt_tokens": 1094,
      "completion_tokens": 61,
      "total_tokens": 1155
    }
  },
  "total_tokens": 4346
}
```

##### `telemetry.retries`
Retry metadata.

- Type: `object | null`
- Required: No

Recommended shape:

```json
{
  "translator_attempts": 1,
  "judge_attempts": {
    "gpt-5.4-mini": 1,
    "gemini-2.5-flash-lite": 1,
    "claude-haiku-4-5": 1
  }
}
```

This field may be partially populated in the initial implementation.

---

### 4.7 `artifacts`

Paths or references to execution artifacts.

#### Fields

##### `artifacts.request_path`
Path or identifier of the serialized request artifact.

- Type: `string | null`
- Required: No

##### `artifacts.translation_raw_path`
Path or identifier of the raw translator artifact.

- Type: `string | null`
- Required: No

##### `artifacts.judges_raw_path`
Path or identifier of the raw judges artifact.

- Type: `string | null`
- Required: No

##### `artifacts.telemetry_path`
Path or identifier of the telemetry artifact.

- Type: `string | null`
- Required: No

---

## 5. Enumerations

### 5.1 Translation status
- `success`
- `failed`

### 5.2 Judge verdict
- `correct`
- `incorrect`

### 5.3 Final verdict
- `correct`
- `incorrect`
- `null`

### 5.4 Final outcome
- `correct`
- `semantic_incorrect`
- `pipeline_error`

### 5.5 Semantic failure categories
- `omission`
- `divergence`
- `structural`

### 5.6 Pipeline error categories
- `timeout`
- `provider_error`
- `invalid_output`
- `parsing_failure`
- `empty_response`

---

## 6. Aggregation Rules

### 6.1 Favorable votes
`judging.favorable_votes` is the number of votes whose `verdict = "correct"`.

### 6.2 Final outcome
The execution outcome is determined as follows:

1. if the translation stage fails before a valid judging stage, then:
   - `summary.final_outcome = "pipeline_error"`
   - `summary.final_verdict = null`

2. if judging is completed and favorable votes are greater than or equal to the majority threshold, then:
   - `summary.final_outcome = "correct"`
   - `summary.final_verdict = "correct"`

3. if judging is completed and favorable votes are below the majority threshold, then:
   - `summary.final_outcome = "semantic_incorrect"`
   - `summary.final_verdict = "incorrect"`

### 6.3 Aggregated semantic failure set
`summary.semantic_failure_set` is the union of all `semantic_failure_set` values found in votes with `verdict = "incorrect"`.

### 6.4 Primary semantic category
`summary.semantic_primary_category` is derived from `summary.semantic_failure_set` using the following precedence:

1. `structural`
2. `divergence`
3. `omission`

If `summary.semantic_failure_set` is empty, then `semantic_primary_category = null`.

### 6.5 Pipeline error type
`summary.pipeline_error_type` is the aggregated technical category assigned when the execution fails before a valid judging stage.

Suggested mapping from lower-level internal error signals:

- transport timeout or timeout exception -> `timeout`
- provider-side response or service failure -> `provider_error`
- malformed but non-empty model output -> `invalid_output`
- contract/schema/parsing failure -> `parsing_failure`
- empty model response -> `empty_response`

---

## 7. Compatibility Notes

### 7.1 Relationship to v1
The v2 response is a new response contract exposed by `/v2/translate`.

The legacy `/v1/translate` response remains available and unchanged.

### 7.2 Main structural changes in v2
Compared to v1, v2 introduces:

- explicit `schema_version`
- explicit `run` metadata
- `judging` as the canonical location for votes
- explicit `final_outcome`
- explicit `pipeline_error_type`
- explicit aggregated semantic failure fields
- explicit CLI normalization versioning

### 7.3 Removed field
The `confidence` field is intentionally omitted from v2.0 because no stable semantics, scale, or population policy has been defined for it yet.

---

## 8. Examples

### 8.1 Successful execution

```json
{
  "schema_version": "2.0",
  "run": {
    "run_id": "2e7b0c6f-2c15-4e8d-8b11-1a2b3c4d5e6f",
    "request_id": "2e7b0c6f-2c15-4e8d-8b11-1a2b3c4d5e6f",
    "api_version": "v2",
    "timestamp_start": "2026-04-12T21:14:33Z",
    "timestamp_end": "2026-04-12T21:15:04Z",
    "translator_model": "gpt-5.4-pro",
    "judge_models": [
      "gpt-5.4-mini",
      "gemini-2.5-flash-lite",
      "claude-haiku-4-5"
    ]
  },
  "translation": {
    "status": "success",
    "cli_lines": [
      "vlan 20",
      "name usuarios",
      "interface vlan 20",
      "description usuarios",
      "ip address 192.168.20.1/24",
      "no shutdown"
    ],
    "raw_text": "vlan 20
name usuarios
interface vlan 20
description usuarios
ip address 192.168.20.1/24
no shutdown",
    "normalization_version": "v1",
    "normalized_cli_lines": [
      "vlan 20",
      "name usuarios",
      "interface vlan 20",
      "description usuarios",
      "ip address 192.168.20.1/24",
      "no shutdown"
    ]
  },
  "judging": {
    "total_judges": 3,
    "favorable_votes": 3,
    "votes": [
      {
        "judge_model": "gpt-5.4-mini",
        "verdict": "correct",
        "semantic_failure_set": [],
        "semantic_primary_category": null,
        "evidence_map": []
      },
      {
        "judge_model": "gemini-2.5-flash-lite",
        "verdict": "correct",
        "semantic_failure_set": [],
        "semantic_primary_category": null,
        "evidence_map": []
      },
      {
        "judge_model": "claude-haiku-4-5",
        "verdict": "correct",
        "semantic_failure_set": [],
        "semantic_primary_category": null,
        "evidence_map": []
      }
    ]
  },
  "summary": {
    "final_verdict": "correct",
    "final_outcome": "correct",
    "semantic_failure_set": [],
    "semantic_primary_category": null,
    "pipeline_error": false,
    "pipeline_error_type": null,
    "majority_threshold": 2,
    "judge_agreement_profile": {
      "correct_votes": 3,
      "incorrect_votes": 0
    }
  },
  "telemetry": {
    "translator_latency_ms": 8421,
    "judges_latency_ms": {
      "gpt-5.4-mini": 3120,
      "gemini-2.5-flash-lite": 2711,
      "claude-haiku-4-5": 2894
    },
    "total_latency_ms": 17146,
    "tokens": {
      "translator": {
        "prompt_tokens": 812,
        "completion_tokens": 94,
        "total_tokens": 906
      },
      "judges": {
        "gpt-5.4-mini": {
          "prompt_tokens": 1094,
          "completion_tokens": 61,
          "total_tokens": 1155
        },
        "gemini-2.5-flash-lite": {
          "prompt_tokens": 1087,
          "completion_tokens": 44,
          "total_tokens": 1131
        },
        "claude-haiku-4-5": {
          "prompt_tokens": 1102,
          "completion_tokens": 52,
          "total_tokens": 1154
        }
      },
      "total_tokens": 4346
    }
  },
  "artifacts": {
    "request_path": "artifacts/request.json",
    "translation_raw_path": "artifacts/translation_raw.json",
    "judges_raw_path": "artifacts/judges_raw.json",
    "telemetry_path": "artifacts/telemetry.json"
  }
}
```

### 8.2 Semantic failure

```json
{
  "schema_version": "2.0",
  "run": {
    "run_id": "run-002",
    "request_id": "run-002",
    "api_version": "v2",
    "timestamp_start": "2026-04-12T22:03:10Z",
    "timestamp_end": "2026-04-12T22:03:46Z",
    "translator_model": "deepseek-reasoner",
    "judge_models": [
      "gpt-5.4-mini",
      "gemini-2.5-flash-lite",
      "claude-haiku-4-5"
    ]
  },
  "translation": {
    "status": "success",
    "cli_lines": [
      "interface Vlanif30",
      "ipv6 address 2001:db8:30::1/64"
    ],
    "raw_text": "interface Vlanif30
ipv6 address 2001:db8:30::1/64",
    "normalization_version": "v1",
    "normalized_cli_lines": [
      "interface Vlanif30",
      "ipv6 address 2001:db8:30::1/64"
    ]
  },
  "judging": {
    "total_judges": 3,
    "favorable_votes": 0,
    "votes": [
      {
        "judge_model": "gpt-5.4-mini",
        "verdict": "incorrect",
        "semantic_failure_set": ["omission"],
        "semantic_primary_category": "omission",
        "evidence_map": [
          {
            "dsm_path": "dsm.interface.enabled",
            "status": "missing",
            "cli_lines": []
          }
        ]
      },
      {
        "judge_model": "gemini-2.5-flash-lite",
        "verdict": "incorrect",
        "semantic_failure_set": ["omission", "structural"],
        "semantic_primary_category": "structural",
        "evidence_map": [
          {
            "dsm_path": "dsm.interface.enabled",
            "status": "missing",
            "cli_lines": []
          }
        ]
      },
      {
        "judge_model": "claude-haiku-4-5",
        "verdict": "incorrect",
        "semantic_failure_set": ["omission"],
        "semantic_primary_category": "omission",
        "evidence_map": [
          {
            "dsm_path": "dsm.interface.enabled",
            "status": "missing",
            "cli_lines": []
          }
        ]
      }
    ]
  },
  "summary": {
    "final_verdict": "incorrect",
    "final_outcome": "semantic_incorrect",
    "semantic_failure_set": ["omission", "structural"],
    "semantic_primary_category": "structural",
    "pipeline_error": false,
    "pipeline_error_type": null,
    "majority_threshold": 2,
    "judge_agreement_profile": {
      "correct_votes": 0,
      "incorrect_votes": 3
    }
  },
  "telemetry": {
    "translator_latency_ms": 12431,
    "judges_latency_ms": {
      "gpt-5.4-mini": 3320,
      "gemini-2.5-flash-lite": 2810,
      "claude-haiku-4-5": 2991
    },
    "total_latency_ms": 21552,
    "tokens": {
      "translator": {
        "prompt_tokens": 845,
        "completion_tokens": 41,
        "total_tokens": 886
      },
      "judges": {
        "gpt-5.4-mini": {
          "prompt_tokens": 1118,
          "completion_tokens": 72,
          "total_tokens": 1190
        },
        "gemini-2.5-flash-lite": {
          "prompt_tokens": 1113,
          "completion_tokens": 66,
          "total_tokens": 1179
        },
        "claude-haiku-4-5": {
          "prompt_tokens": 1121,
          "completion_tokens": 58,
          "total_tokens": 1179
        }
      },
      "total_tokens": 4434
    }
  },
  "artifacts": {
    "request_path": "artifacts/request.json",
    "translation_raw_path": "artifacts/translation_raw.json",
    "judges_raw_path": "artifacts/judges_raw.json",
    "telemetry_path": "artifacts/telemetry.json"
  }
}
```

### 8.3 Pipeline error

```json
{
  "schema_version": "2.0",
  "run": {
    "run_id": "run-003",
    "request_id": "run-003",
    "api_version": "v2",
    "timestamp_start": "2026-04-12T22:40:05Z",
    "timestamp_end": "2026-04-12T22:45:08Z",
    "translator_model": "grok-4-1-fast-reasoning",
    "judge_models": [
      "gpt-5.4-mini",
      "gemini-2.5-flash-lite",
      "claude-haiku-4-5"
    ]
  },
  "translation": {
    "status": "failed",
    "cli_lines": [],
    "raw_text": null,
    "normalization_version": "v1",
    "normalized_cli_lines": []
  },
  "judging": {
    "total_judges": 3,
    "favorable_votes": 0,
    "votes": []
  },
  "summary": {
    "final_verdict": null,
    "final_outcome": "pipeline_error",
    "semantic_failure_set": [],
    "semantic_primary_category": null,
    "pipeline_error": true,
    "pipeline_error_type": "timeout",
    "majority_threshold": 2,
    "judge_agreement_profile": null
  },
  "telemetry": {
    "translator_latency_ms": 300000,
    "judges_latency_ms": {},
    "total_latency_ms": 300000,
    "tokens": {
      "translator": {
        "prompt_tokens": null,
        "completion_tokens": null,
        "total_tokens": null
      },
      "judges": {},
      "total_tokens": null
    }
  },
  "artifacts": {
    "request_path": "artifacts/request.json",
    "translation_raw_path": "artifacts/translation_raw.json",
    "judges_raw_path": null,
    "telemetry_path": "artifacts/telemetry.json"
  }
}
```
