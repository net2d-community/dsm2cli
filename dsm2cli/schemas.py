"""Public request and response schemas for dsm2cli.

This module defines the Pydantic models used by the Python API, Web API, CLI
helpers, examples, and experiment artifacts. The schemas represent the public
contract of the observable DSM-to-CLI translation-and-assessment pipeline.

The models are intentionally data-oriented. They describe requests, translation
results, evaluator votes, aggregated summaries, errors, timing, and token usage,
but they do not execute translation, semantic assessment, aggregation, or network
configuration.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# =========================
# Error model (API-ready)
# =========================

ErrorType = Literal[
    "provider_not_configured",
    "transport",
    "response_error",
    "json_parse",
    "schema_validation",
    "contract",
    "unknown",
]


class ErrorInfo(BaseModel):
    """A small, JSON-friendly error envelope.

    This is meant to be safe to expose via an API.
    """

    type: ErrorType
    message: str

    # Helpful metadata (optional)
    where: Optional[str] = None  # e.g., "translator" or "judge:judge1"
    provider: Optional[str] = None
    model: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


# =========================
# Core specs
# =========================

class DeviceSpec(BaseModel):
    """Target device metadata used by translator and judge stages.
    
    The fields identify the intended manufacturer/platform context for CLI
    generation and semantic assessment. The schema does not represent live device
    state or connection parameters.
    """
    manufacturer: str
    model: str
    platform: str
    name: str


class ModelSpec(BaseModel):
    """
    Model configuration for translator or judge.

    Notes:
    - `params` is intentionally free-form, because each provider has different knobs.
    - `role` is optional for the translator but recommended for judges (e.g., 'judge1').
    """
    role: Optional[str] = None
    provider: str
    model: str
    version: Optional[str] = None
    params: Dict[str, Any] = Field(default_factory=dict)


# =========================
# Translator output
# =========================

TranslationStatus = Literal["ok", "unsupported"]


class TranslationArtifacts(BaseModel):
    """Auxiliary translation artifacts returned by the translator stage.
    
    Artifacts are intended for inspection and reproducibility. They may include
    provider-specific or prompt-related metadata, but they are not used to decide the
    final semantic verdict.
    """
    translator_prompt_sha256: Optional[str] = None
    translator_output_sha256: Optional[str] = None


class TranslationTimingMs(BaseModel):
    """Timing information for the translation stage in milliseconds."""
    translator: Optional[int] = None


class TranslationResult(BaseModel):
    """Structured result produced by the DSM-to-CLI translation stage.
    
    A successful result contains generated CLI lines and normalized CLI lines. A
    failed or unsupported result carries structured errors while preserving the
    response contract.
    """
    status: TranslationStatus
    cli: List[str] = Field(default_factory=list)
    artifacts: Optional[TranslationArtifacts] = None
    timing_ms: Optional[TranslationTimingMs] = None
    error: Optional[ErrorInfo] = None


# =========================
# Judge output (Vote)
# =========================

Verdict = Literal["correct", "incorrect"]
IncorrectType = Literal["omission", "divergence", "structural"]


class EvidenceMapItem(BaseModel):
    """Evidence item linking a semantic finding to DSM or CLI references.
    
    Evidence maps help locate where a judged omission, divergence, or structural
    issue was identified during semantic assessment.
    """
    dsm_path: str
    expected: Any
    cli_line: int


class Finding(BaseModel):
    """Structured semantic finding reported by an evaluator.
    
    Findings describe concrete issues identified during assessment, such as missing
    intent elements, divergent values, or structurally invalid CLI.
    """
    type: IncorrectType
    dsm_path: str
    details: str


class Vote(BaseModel):
    """Individual evaluator vote for one generated CLI output.
    
    A vote records the judge identity, verdict, semantic failure categories,
    evidence, and optional error information. Votes are later summarized by the
    aggregation stage.
    """
    judge_role: str
    verdict: Verdict
    incorrect_types: Optional[List[IncorrectType]] = None
    evidence_map: Optional[List[EvidenceMapItem]] = None
    findings: Optional[List[Finding]] = None
    error: Optional[ErrorInfo] = None


# =========================
# Aggregation / Summary
# =========================

class CountPct(BaseModel):
    """Count and percentage pair used in aggregated summaries."""
    count: int
    pct: float


class IncorrectTypeSummary(BaseModel):
    """Aggregated count and percentage for one semantic failure category."""
    count: int
    pct_among_incorrect: float


class Summary(BaseModel):
    """Aggregated semantic assessment summary for a pipeline execution.
    
    The summary reports the final verdict, vote counts, agreement percentage, and
    semantic failure distribution across evaluator votes.
    """
    correct: CountPct
    incorrect: CountPct
    incorrect_types: Dict[IncorrectType, IncorrectTypeSummary] = Field(default_factory=dict)


class JudgePolicy(BaseModel):
    """
    Policy metadata to make responses self-describing and reproducible.
    This mirrors the contracts in docs/.
    """
    semantic_strict: bool = True
    no_defaults_no_prior_state: bool = True
    judge_count: int
    majority_threshold: int
    error_types: List[IncorrectType] = Field(default_factory=lambda: ["omission", "divergence", "structural"])


class TimingMs(BaseModel):
    """Pipeline timing metrics in milliseconds.
    
    Timing values are telemetry for observability and comparison. They do not affect
    translation output or semantic verdicts.
    """
    translator: Optional[int] = None
    judges: Optional[Dict[str, int]] = None
    total_judging: Optional[int] = None




# =========================
# Token usage (optional)
# =========================

class TokenUsage(BaseModel):
    """Token usage for a single provider interaction.
    
    Counts may be partially unavailable depending on provider metadata. Missing
    values are represented as None rather than inferred from unrelated fields.
    """
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


class TokensUsage(BaseModel):
    """Token usage grouped by pipeline stage.
    
    The schema separates translator, evaluator, and total token usage so experiments
    can compare cost distribution across pipeline profiles.
    """
    translator: Optional[TokenUsage] = None
    judges: Optional[Dict[str, TokenUsage]] = None
    total: Optional[TokenUsage] = None


# =========================
# Tokens per second (derived)
# =========================

class TokensPerSec(BaseModel):
    """Derived throughput metrics expressed as tokens per second."""
    translator: Optional[float] = None
    judges: Optional[Dict[str, float]] = None
    total: Optional[float] = None

# =========================
# Request / Response
# =========================

class Dsm2CliRequest(BaseModel):
    """
    MVP request for the core service (framework-agnostic).

    - `dsm` is free-form JSON (dict).
    - `device` is metadata; not part of normative DSM fields.
    - `translator` is a single model spec.
    - `judges` is a list of model specs; each must have a unique role.
    """
    device: DeviceSpec
    dsm: Dict[str, Any]

    translator: ModelSpec
    judges: List[ModelSpec] = Field(default_factory=list)


class Dsm2CliResponse(BaseModel):
    """
    MVP response for the core service.
    """
    request_id: str
    timestamp: datetime

    input: Dsm2CliRequest

    translation: TranslationResult

    policy: Optional[JudgePolicy] = None
    votes: Optional[List[Vote]] = None
    summary: Optional[Summary] = None
    timing_ms: Optional[TimingMs] = None
    tokens_usage: Optional[TokensUsage] = None
    tokens_per_sec: Optional[TokensPerSec] = None

    # Optional consolidated list of errors (useful for API consumers)
    errors: Optional[List[ErrorInfo]] = None
