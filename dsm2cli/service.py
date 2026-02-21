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
    TranslationResult,
    Vote,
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
    translation = translator.translate(request.device, request.dsm, request.translator)
    t1 = time.perf_counter()
    translator_ms = int(round((t1 - t0) * 1000))

    timing = TimingMs(
        translator=translator_ms,
        judges={},
        total_judging=None,
    )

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
            errors=errors,
        )

    # ---- Judging ----
    votes: List[Vote] = []
    j0 = time.perf_counter()

    for js in request.judges:
        judge_role = js.role or "judge"
        v0 = time.perf_counter()
        vote = judge.evaluate(judge_role, request.device, request.dsm, translation.cli, js)
        v1 = time.perf_counter()

        timing.judges[judge_role] = int(round((v1 - v0) * 1000))
        votes.append(vote)

    j1 = time.perf_counter()
    timing.total_judging = int(round((j1 - j0) * 1000))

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
        errors=errors,
    )