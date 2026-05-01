"""Core orchestration service for the dsm2cli pipeline.

This module coordinates the complete DSM-to-CLI workflow:

1. execute the translator stage;
2. execute the independent semantic assessment stage;
3. collect votes, timing, token usage, throughput, and errors;
4. return a single structured response.

The functions in this module are intentionally framework-agnostic. They are used
by the Python API, command-line helpers, and Web API layer without depending on
FastAPI, Docker, or any external execution environment.

This module does not implement formal verification or device execution. Its role
is to provide an observable translation-and-assessment pipeline with structured
artifacts for inspection and reproducibility.
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from .aggregator import aggregate_votes
from .schemas import (
    Dsm2CliRequest,
    Dsm2CliResponse,
    ErrorInfo,
    JudgePolicy,
    TimingMs,
    TokensUsage,
    TokenUsage,
    TokensPerSec,
    TranslationResult,
    Vote,
)


class TranslatorProtocol:
    """
    Minimal protocol for Translator implementations.
    """
    def translate(self, device, dsm, model_spec) -> TranslationResult:  # pragma: no cover
        """Translate a DSM into vendor-specific CLI.

        Concrete implementations may use LLMs, stubs, templates, or any other
        backend, as long as they return a TranslationResult compatible with the
        public dsm2cli response contract.
        """
        raise NotImplementedError


class JudgeProtocol:
    """
    Minimal protocol for Judge implementations.
    """
    def evaluate(self, judge_role: str, device, dsm, cli, model_spec) -> Vote:  # pragma: no cover
        """Evaluate semantic adherence between the DSM and generated CLI.

        Concrete implementations are expected to return a structured Vote. The
        assessment is semantic and policy-based; it is not formal verification
        and does not execute commands on real or emulated devices.
        """
        raise NotImplementedError


def _collect_errors(translation: TranslationResult, votes: Optional[List[Vote]] = None) -> Optional[List[ErrorInfo]]:
    """
    Consolidate all structured errors into response.errors.
    - translation.error
    - each vote.error
    Returns None if empty.
    """
    errors: List[ErrorInfo] = []

    if translation and translation.error is not None:
        errors.append(translation.error)

    if votes:
        for v in votes:
            if v and v.error is not None:
                errors.append(v.error)

    return errors or None




def _to_token_usage(u) -> Optional[TokenUsage]:
    """Normalize provider token usage into the public TokenUsage schema.

    Providers may expose token accounting through different concrete classes or
    compatible objects. This helper accepts any object with the attributes
    prompt_tokens, completion_tokens, and total_tokens.

    When prompt and completion counts are available, total_tokens is recomputed
    as prompt + completion to keep the artifact consistent across providers.

    Returns None when usage metadata is absent or cannot be normalized. Token
    accounting is telemetry only and never affects translation, judging, or
    verdict aggregation.
    """
    if u is None:
        return None
    # Accept any object with attributes prompt_tokens/completion_tokens/total_tokens
    try:
        prompt = getattr(u, "prompt_tokens", None)
        completion = getattr(u, "completion_tokens", None)
        total = getattr(u, "total_tokens", None)
        # Normalize total_tokens: always prompt+completion when both are available.
        if prompt is not None and completion is not None:
            total = int(prompt) + int(completion)
        return TokenUsage(
            prompt_tokens=prompt,
            completion_tokens=completion,
            total_tokens=total,
        )
    except Exception:
        return None


def _effective_total(u: TokenUsage) -> Optional[int]:
    """Return the best available total token count for one pipeline stage.

    The preferred value is total_tokens when reported directly. If it is missing
    but prompt and completion counts are available, the total is derived from
    their sum. If neither strategy is possible, None is returned.

    This conservative behavior allows partially reported provider usage metadata
    to be represented without inventing unavailable values.
    """
    if u.total_tokens is not None:
        return u.total_tokens
    if u.prompt_tokens is not None and u.completion_tokens is not None:
        return int(u.prompt_tokens) + int(u.completion_tokens)
    return None


def _compute_tokens_total(tokens: List[TokenUsage]) -> Optional[TokenUsage]:
    """Aggregate token usage across translator and judge stages.

    The input list contains normalized TokenUsage objects for the stages that
    reported usage metadata. Missing fields are ignored independently: prompt,
    completion, and total counts are summed only when at least one value is
    available for that field.

    The resulting TokenUsage is used exclusively for cost/telemetry reporting in
    the response artifact. It does not affect the generated CLI, evaluator votes,
    final summary, or error handling.
    """
    if not tokens:
        return None

    p_vals = [t.prompt_tokens for t in tokens if t.prompt_tokens is not None]
    c_vals = [t.completion_tokens for t in tokens if t.completion_tokens is not None]
    tot_vals = [(_effective_total(t) or None) for t in tokens]
    tot_vals = [v for v in tot_vals if v is not None]

    prompt_total = sum(p_vals) if p_vals else None
    completion_total = sum(c_vals) if c_vals else None
    total_total = sum(tot_vals) if tot_vals else None

    if prompt_total is None and completion_total is None and total_total is None:
        return None

    return TokenUsage(
        prompt_tokens=prompt_total,
        completion_tokens=completion_total,
        total_tokens=total_total,
    )


def _tps(total_tokens: int | None, ms: int | None) -> float | None:
    """Compute tokens per second from token count and elapsed milliseconds.

    Returns None when either value is unavailable or when the measured duration
    is zero/non-positive. The metric is derived telemetry and is intentionally
    provider-agnostic.
    """
    if total_tokens is None or ms is None:
        return None
    if ms <= 0:
        return None
    return float(total_tokens) / (float(ms) / 1000.0)

def run_dsm2cli(
    request: Dsm2CliRequest,
    translator: TranslatorProtocol,
    judge: JudgeProtocol,
    *,
    include_policy: bool = True,
) -> Dsm2CliResponse:
    """
    Orchestrates the DSM -> CLI translation and multi-judge evaluation.

    MVP notes:
    - Synchronous execution.
    - No retries / no parallelism.
    - No persistence.
    - Assumes request schemas are already validated (Pydantic).
    """
    request_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).astimezone()  # local tz offset in ISO output

    # ---- Translation ----
    t0 = time.perf_counter()
    # Translator (with optional token usage)
    tr_usage = None
    if hasattr(translator, "translate_with_usage"):
        translation, tr_usage = translator.translate_with_usage(request.device, request.dsm, request.translator)  # type: ignore[attr-defined]
    else:
        translation = translator.translate(request.device, request.dsm, request.translator)
    t1 = time.perf_counter()
    translator_ms = int(round((t1 - t0) * 1000))

    timing = TimingMs(
        translator=translator_ms,
        judges={},
        total_judging=None,
    )

    tokens_usage = TokensUsage(translator=_to_token_usage(tr_usage), judges={}, total=None)

    # If unsupported, return early (no votes/summary)
    if translation.status != "ok":
        policy = None
        if include_policy:
            policy = JudgePolicy(
                judge_count=len(request.judges),
                majority_threshold=(len(request.judges) // 2) + 1 if request.judges else 0,
            )

        errors = _collect_errors(translation, votes=None)

        return Dsm2CliResponse(
            request_id=request_id,
            timestamp=timestamp,
            input=request,
            translation=translation,
            policy=policy,
            votes=None,
            summary=None,
            timing_ms=timing,
            tokens_usage=tokens_usage,
            tokens_per_sec=TokensPerSec(
                translator=_tps(tokens_usage.translator.total_tokens if tokens_usage.translator else None, timing.translator),
                judges=None,
                total=None,
            ),
            errors=errors,
        )

    # ---- Judging ----
    votes: List[Vote] = []
    j0 = time.perf_counter()

    for js in request.judges:
        judge_role = js.role or "judge"
        v0 = time.perf_counter()
        j_usage = None
        if hasattr(judge, "evaluate_with_usage"):
            vote, j_usage = judge.evaluate_with_usage(judge_role, request.device, request.dsm, translation.cli, js)  # type: ignore[attr-defined]
        else:
            vote = judge.evaluate(judge_role, request.device, request.dsm, translation.cli, js)
        v1 = time.perf_counter()

        timing.judges[judge_role] = int(round((v1 - v0) * 1000))
        if j_usage is not None:
            tokens_usage.judges[judge_role] = _to_token_usage(j_usage)
        votes.append(vote)

    j1 = time.perf_counter()
    timing.total_judging = int(round((j1 - j0) * 1000))

    # Compute aggregated token usage
    _parts = []
    if tokens_usage.translator is not None:
        _parts.append(tokens_usage.translator)
    if tokens_usage.judges:
        for _ju in tokens_usage.judges.values():
            if _ju is not None:
                _parts.append(_ju)
    tokens_usage.total = _compute_tokens_total(_parts) if _parts else None

    # Compute tokens_per_sec (derived; provider-agnostic)
    tps = TokensPerSec(translator=None, judges={}, total=None)

    if tokens_usage.translator is not None:
        tps.translator = _tps(tokens_usage.translator.total_tokens, timing.translator)

    if tokens_usage.judges:
        for role, u in tokens_usage.judges.items():
            if u is not None:
                tps.judges[role] = _tps(u.total_tokens, (timing.judges or {}).get(role))
    if not tps.judges:
        tps.judges = None

    total_ms = None
    if timing.translator is not None and timing.total_judging is not None:
        total_ms = int(timing.translator) + int(timing.total_judging)
    if tokens_usage.total is not None:
        tps.total = _tps(tokens_usage.total.total_tokens, total_ms)

    if not tokens_usage.judges:
        tokens_usage.judges = None

    # ---- Aggregate ----
    summary = aggregate_votes(votes)

    policy = None
    if include_policy:
        judge_count = len(request.judges)
        policy = JudgePolicy(
            judge_count=judge_count,
            majority_threshold=(judge_count // 2) + 1 if judge_count else 0,
        )

    errors = _collect_errors(translation, votes=votes)

    return Dsm2CliResponse(
        request_id=request_id,
        timestamp=timestamp,
        input=request,
        translation=translation,
        policy=policy,
        votes=votes,
        summary=summary,
        timing_ms=timing,
        tokens_usage=tokens_usage,
        tokens_per_sec=tps,
        errors=errors,
    )