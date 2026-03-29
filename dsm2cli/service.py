from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from .aggregator import aggregate_votes
from .schemas import (
    Dsm2CliRequest,
    Dsm2CliResponse,
    Dsm2CliResponseV2,
    ErrorInfo,
    JudgePolicy,
    TimingMs,
    TokensUsage,
    TokenUsage,
    TokensPerSec,
    TranslationResult,
    Vote,

    # v2
    ArtifactsV2,
    FinalOutcomeV2,
    FinalVerdictV2,
    JudgeAgreementProfileV2,
    JudgeVoteV2,
    JudgingResultV2,
    PipelineErrorType,
    RetriesV2,
    RunMetaV2,
    SummaryV2,
    TelemetryV2,
    TokenUsageV2,
    TokensBlockV2,
    TranslationResultV2,
)


class TranslatorProtocol:
    """
    Minimal protocol for Translator implementations.
    """
    def translate(self, device, dsm, model_spec) -> TranslationResult:  # pragma: no cover
        raise NotImplementedError


class JudgeProtocol:
    """
    Minimal protocol for Judge implementations.
    """
    def evaluate(self, judge_role: str, device, dsm, cli, model_spec) -> Vote:  # pragma: no cover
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
    if u.total_tokens is not None:
        return u.total_tokens
    if u.prompt_tokens is not None and u.completion_tokens is not None:
        return int(u.prompt_tokens) + int(u.completion_tokens)
    return None


def _compute_tokens_total(tokens: List[TokenUsage]) -> Optional[TokenUsage]:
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
    if total_tokens is None or ms is None:
        return None
    if ms <= 0:
        return None
    return float(total_tokens) / (float(ms) / 1000.0)

def _map_translation_status_v2(status: str) -> str:
    return "success" if status == "ok" else "failed"


def _primary_semantic_category(types: List[str]) -> Optional[str]:
    if not types:
        return None
    if "structural" in types:
        return "structural"
    if "divergence" in types:
        return "divergence"
    if "omission" in types:
        return "omission"
    return None


def _aggregate_semantic_failure_set(votes: Optional[List[Vote]]) -> List[str]:
    if not votes:
        return []

    s = set()
    for v in votes:
        if v.verdict != "incorrect":
            continue
        for t in (v.incorrect_types or []):
            s.add(t)
    # fixed ordering for stability
    ordered = []
    for t in ["omission", "divergence", "structural"]:
        if t in s:
            ordered.append(t)
    return ordered


def _majority_threshold(n: int) -> int:
    return (n // 2) + 1 if n > 0 else 0


def _judge_agreement_profile(votes: Optional[List[Vote]]) -> Optional[JudgeAgreementProfileV2]:
    if not votes:
        return None
    correct_votes = sum(1 for v in votes if v.verdict == "correct")
    incorrect_votes = sum(1 for v in votes if v.verdict == "incorrect")
    return JudgeAgreementProfileV2(
        correct_votes=correct_votes,
        incorrect_votes=incorrect_votes,
    )


def _map_pipeline_error_type(err: Optional[ErrorInfo]) -> Optional[str]:
    if err is None:
        return None

    if err.details:
        hinted = err.details.get("pipeline_error_type")
        if hinted in {"timeout", "provider_error", "invalid_output", "parsing_failure", "empty_response"}:
            return hinted

    t = err.type
    msg = (err.message or "").lower()

    if "timeout" in msg:
        return "timeout"
    if "empty" in msg or "blank" in msg or "null content" in msg:
        return "empty_response"
    if t == "transport":
        return "provider_error"
    if t in {"provider_not_configured", "response_error", "unknown"}:
        if "unexpected response structure" in msg:
            return "invalid_output"
        return "provider_error"
    if t in {"json_parse", "schema_validation", "contract"}:
        if "unsupported/failure without structured error information" in msg:
            return "invalid_output"
        return "parsing_failure"
    return "provider_error"


def _to_token_usage_v2(u: Optional[TokenUsage]) -> Optional[TokenUsageV2]:
    if u is None:
        return None
    return TokenUsageV2(
        prompt_tokens=u.prompt_tokens,
        completion_tokens=u.completion_tokens,
        total_tokens=u.total_tokens,
    )


def _to_tokens_block_v2(tokens_usage: Optional[TokensUsage]) -> Optional[TokensBlockV2]:
    if tokens_usage is None:
        return None

    translator = _to_token_usage_v2(tokens_usage.translator)
    judges = {}
    if tokens_usage.judges:
        for role, u in tokens_usage.judges.items():
            ju = _to_token_usage_v2(u)
            if ju is not None:
                judges[role] = ju

    total = _to_token_usage_v2(tokens_usage.total)

    return TokensBlockV2(
        translator=translator,
        judges=judges,
        total_tokens=total.total_tokens if total is not None else None,
    )


def _to_translation_v2(translation: TranslationResult) -> TranslationResultV2:
    raw_text = None
    if translation.cli:
        raw_text = "\n".join(translation.cli)

    return TranslationResultV2(
        status=_map_translation_status_v2(translation.status),
        cli_lines=translation.cli or [],
        raw_text=raw_text,
        normalization_version="v1",
        normalized_cli_lines=translation.cli or [],
    )


def _to_judging_v2(votes: List[Vote], judge_models: List[str]) -> JudgingResultV2:
    vote_items: List[JudgeVoteV2] = []

    for vote, judge_model in zip(votes, judge_models):
        incorrect_types = list(vote.incorrect_types or [])
        vote_items.append(
            JudgeVoteV2(
                judge_model=judge_model,
                verdict=vote.verdict,
                semantic_failure_set=incorrect_types,
                semantic_primary_category=_primary_semantic_category(incorrect_types),
                evidence_map=vote.evidence_map,
                findings=vote.findings,
                error=vote.error,
            )
        )

    favorable_votes = sum(1 for v in vote_items if v.verdict == "correct")

    return JudgingResultV2(
        total_judges=len(judge_models),
        favorable_votes=favorable_votes,
        votes=vote_items,
    )


def _build_summary_v2(
    *,
    translation: TranslationResult,
    votes: Optional[List[Vote]],
    total_judges: int,
) -> SummaryV2:
    majority = _majority_threshold(total_judges)

    if translation.status != "ok":
        pipeline_error_type = _map_pipeline_error_type(translation.error)
        return SummaryV2(
            final_verdict=None,
            final_outcome="pipeline_error",
            semantic_failure_set=[],
            semantic_primary_category=None,
            pipeline_error=True,
            pipeline_error_type=pipeline_error_type,
            majority_threshold=majority,
            judge_agreement_profile=None,
        )

    votes = votes or []
    favorable_votes = sum(1 for v in votes if v.verdict == "correct")
    final_verdict: Optional[str] = "correct" if favorable_votes >= majority else "incorrect"
    final_outcome: str = "correct" if favorable_votes >= majority else "semantic_incorrect"

    semantic_failure_set = _aggregate_semantic_failure_set(votes)
    semantic_primary_category = _primary_semantic_category(semantic_failure_set)

    return SummaryV2(
        final_verdict=final_verdict,
        final_outcome=final_outcome,
        semantic_failure_set=semantic_failure_set,
        semantic_primary_category=semantic_primary_category,
        pipeline_error=False,
        pipeline_error_type=None,
        majority_threshold=majority,
        judge_agreement_profile=_judge_agreement_profile(votes),
    )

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

def run_dsm2cli_v2(
    request: Dsm2CliRequest,
    translator: TranslatorProtocol,
    judge: JudgeProtocol,
) -> Dsm2CliResponseV2:
    """
    v2 execution path for benchmark-friendly response shape.

    This keeps the core execution semantics identical to v1,
    but serializes the result using Dsm2CliResponseV2.
    """
    run_id = str(uuid.uuid4())
    request_id = run_id

    timestamp_start = datetime.now(timezone.utc)

    # ---- Translation ----
    t0 = time.perf_counter()
    tr_usage = None
    if hasattr(translator, "translate_with_usage"):
        translation, tr_usage = translator.translate_with_usage(
            request.device, request.dsm, request.translator
        )  # type: ignore[attr-defined]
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

    judge_models = [js.model for js in request.judges]

    # ---- Early return on translation failure ----
    if translation.status != "ok":
        timestamp_end = datetime.now(timezone.utc)

        run = RunMetaV2(
            run_id=run_id,
            request_id=request_id,
            api_version="v2",
            timestamp_start=timestamp_start,
            timestamp_end=timestamp_end,
            translator_model=request.translator.model,
            judge_models=judge_models,
        )

        translation_v2 = _to_translation_v2(translation)

        judging_v2 = JudgingResultV2(
            total_judges=len(judge_models),
            favorable_votes=0,
            votes=[],
        )

        summary_v2 = _build_summary_v2(
            translation=translation,
            votes=None,
            total_judges=len(judge_models),
        )

        telemetry_v2 = TelemetryV2(
            translator_latency_ms=timing.translator,
            judges_latency_ms={},
            total_latency_ms=timing.translator,
            tokens=_to_tokens_block_v2(tokens_usage),
            retries=None,
        )

        return Dsm2CliResponseV2(
            schema_version="2.0",
            run=run,
            translation=translation_v2,
            judging=judging_v2,
            summary=summary_v2,
            telemetry=telemetry_v2,
            artifacts=None,
        )

    # ---- Judging ----
    votes: List[Vote] = []
    j0 = time.perf_counter()

    for js in request.judges:
        judge_role = js.role or "judge"
        judge_key = js.model  # canonical key for v2 telemetry

        v0 = time.perf_counter()
        j_usage = None
        if hasattr(judge, "evaluate_with_usage"):
            vote, j_usage = judge.evaluate_with_usage(
                judge_role, request.device, request.dsm, translation.cli, js
            )  # type: ignore[attr-defined]
        else:
            vote = judge.evaluate(
                judge_role, request.device, request.dsm, translation.cli, js
            )
        v1 = time.perf_counter()

        timing.judges[judge_key] = int(round((v1 - v0) * 1000))
        if j_usage is not None:
            tokens_usage.judges[judge_key] = _to_token_usage(j_usage)

        votes.append(vote)

    j1 = time.perf_counter()
    timing.total_judging = int(round((j1 - j0) * 1000))

    # Aggregate token usage
    parts = []
    if tokens_usage.translator is not None:
        parts.append(tokens_usage.translator)
    if tokens_usage.judges:
        for ju in tokens_usage.judges.values():
            if ju is not None:
                parts.append(ju)
    tokens_usage.total = _compute_tokens_total(parts) if parts else None

    total_latency_ms = None
    if timing.translator is not None and timing.total_judging is not None:
        total_latency_ms = int(timing.translator) + int(timing.total_judging)

    timestamp_end = datetime.now(timezone.utc)

    run = RunMetaV2(
        run_id=run_id,
        request_id=request_id,
        api_version="v2",
        timestamp_start=timestamp_start,
        timestamp_end=timestamp_end,
        translator_model=request.translator.model,
        judge_models=judge_models,
    )

    translation_v2 = _to_translation_v2(translation)
    judging_v2 = _to_judging_v2(votes, judge_models)
    summary_v2 = _build_summary_v2(
        translation=translation,
        votes=votes,
        total_judges=len(judge_models),
    )

    judges_latency_ms = dict(timing.judges or {})

    telemetry_v2 = TelemetryV2(
        translator_latency_ms=timing.translator,
        judges_latency_ms=judges_latency_ms,
        total_latency_ms=total_latency_ms,
        tokens=_to_tokens_block_v2(tokens_usage),
        retries=None,
    )

    return Dsm2CliResponseV2(
        schema_version="2.0",
        run=run,
        translation=translation_v2,
        judging=judging_v2,
        summary=summary_v2,
        telemetry=telemetry_v2,
        artifacts=None,
    )