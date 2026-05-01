"""Vote aggregation helpers for dsm2cli semantic assessment.

This module summarizes individual evaluator votes into response-level counts and
percentages. It deliberately does not decide majority policy by itself; majority
metadata is exposed separately in JudgePolicy so that the response remains
explicit and reproducible.
"""

from __future__ import annotations

from typing import Dict, List

from .schemas import IncorrectType, IncorrectTypeSummary, Summary, Vote, CountPct


def _pct(part: int, total: int) -> float:
    """Return a rounded percentage for count summaries.

    The helper is defensive for empty vote sets and returns 0.0 when the
    denominator is zero or negative.
    """
    if total <= 0:
        return 0.0
    return round((part / total) * 100.0, 4)


def aggregate_votes(votes: List[Vote]) -> Summary:
    """
    Aggregate multiple judge votes into a Summary.

    Rules (MVP):
    - Majority is not decided here; this function only summarizes counts/pcts.
    - incorrect_types are summarized ONLY among incorrect votes.
    - If a vote is incorrect but lacks incorrect_types, we do not infer types.
    """
    judge_count = len(votes)

    correct_votes = sum(1 for v in votes if v.verdict == "correct")
    incorrect_votes = sum(1 for v in votes if v.verdict == "incorrect")

    correct = CountPct(count=correct_votes, pct=_pct(correct_votes, judge_count))
    incorrect = CountPct(count=incorrect_votes, pct=_pct(incorrect_votes, judge_count))

    # Count incorrect types among incorrect votes only
    type_counts: Dict[IncorrectType, int] = {
        "omission": 0,
        "divergence": 0,
        "structural": 0,
    }

    for v in votes:
        if v.verdict != "incorrect":
            continue
        if not v.incorrect_types:
            continue
        for t in v.incorrect_types:
            if t in type_counts:
                type_counts[t] += 1

    incorrect_types: Dict[IncorrectType, IncorrectTypeSummary] = {}
    for t, cnt in type_counts.items():
        incorrect_types[t] = IncorrectTypeSummary(
            count=cnt,
            pct_among_incorrect=_pct(cnt, incorrect_votes),
        )

    return Summary(
        correct=correct,
        incorrect=incorrect,
        incorrect_types=incorrect_types,
    )
