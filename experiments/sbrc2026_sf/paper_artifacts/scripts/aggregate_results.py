#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Dict, Iterable, List, Optional


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def safe_get(d: Dict[str, Any], *keys: str) -> Any:
    cur: Any = d
    for key in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return cur


def as_int(value: Any) -> Optional[int]:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def as_float(value: Any) -> Optional[float]:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def avg(values: Iterable[Optional[float]]) -> Optional[float]:
    cleaned = [float(v) for v in values if v is not None]
    return mean(cleaned) if cleaned else None


def infer_final_verdict(response: Dict[str, Any]) -> str:
    summary = response.get("summary") or {}
    policy = response.get("policy") or {}
    correct = as_int(safe_get(summary, "correct", "count"))
    threshold = as_int(policy.get("majority_threshold"))

    if correct is not None and threshold is not None:
        return "correct" if correct >= threshold else "incorrect"

    votes = response.get("votes") or []
    if votes:
        correct_votes = sum(1 for v in votes if v.get("verdict") == "correct")
        threshold = (len(votes) // 2) + 1
        return "correct" if correct_votes >= threshold else "incorrect"

    return "unknown"


def parse_run(run_dir: Path) -> Dict[str, Any]:
    metadata = load_json(run_dir / "metadata.json")
    response = load_json(run_dir / "response.json")

    policy = response.get("policy") or {}
    summary = response.get("summary") or {}
    timing_ms = response.get("timing_ms") or {}
    tokens_usage = response.get("tokens_usage") or {}
    tokens_per_sec = response.get("tokens_per_sec") or {}
    translation = response.get("translation") or {}
    votes = response.get("votes") or []

    judge_count = as_int(policy.get("judge_count"))
    if judge_count is None:
        judge_count = len(votes)

    correct_votes = as_int(safe_get(summary, "correct", "count"))
    incorrect_votes = as_int(safe_get(summary, "incorrect", "count"))

    if correct_votes is None and votes:
        correct_votes = sum(1 for v in votes if v.get("verdict") == "correct")
    if incorrect_votes is None and votes:
        incorrect_votes = sum(1 for v in votes if v.get("verdict") == "incorrect")

    omission_count = as_int(safe_get(summary, "incorrect_types", "omission", "count")) or 0
    divergence_count = as_int(safe_get(summary, "incorrect_types", "divergence", "count")) or 0
    structural_count = as_int(safe_get(summary, "incorrect_types", "structural", "count")) or 0

    translator_ms = as_float(safe_get(timing_ms, "translator"))
    total_judging_ms = as_float(safe_get(timing_ms, "total_judging"))
    total_latency_ms = None
    if translator_ms is not None and total_judging_ms is not None:
        total_latency_ms = translator_ms + total_judging_ms

    translator_total_tokens = as_int(safe_get(tokens_usage, "translator", "total_tokens"))
    total_tokens = as_int(safe_get(tokens_usage, "total", "total_tokens"))

    translator_tps = as_float(safe_get(tokens_per_sec, "translator"))
    total_tps = as_float(safe_get(tokens_per_sec, "total"))

    return {
        "run_dir": run_dir.name,
        "scenario": metadata.get("scenario", ""),
        "profile": metadata.get("profile", ""),
        "repetition": metadata.get("repetition", ""),
        "http_status": metadata.get("http_status", ""),
        "duration_seconds": metadata.get("duration_seconds", ""),
        "translation_status": translation.get("status", ""),
        "judge_count": judge_count if judge_count is not None else "",
        "correct_votes": correct_votes if correct_votes is not None else "",
        "incorrect_votes": incorrect_votes if incorrect_votes is not None else "",
        "final_verdict": infer_final_verdict(response),
        "omission_count": omission_count,
        "divergence_count": divergence_count,
        "structural_count": structural_count,
        "translator_ms": translator_ms if translator_ms is not None else "",
        "total_judging_ms": total_judging_ms if total_judging_ms is not None else "",
        "total_latency_ms": total_latency_ms if total_latency_ms is not None else "",
        "translator_total_tokens": translator_total_tokens if translator_total_tokens is not None else "",
        "total_tokens": total_tokens if total_tokens is not None else "",
        "translator_tps": translator_tps if translator_tps is not None else "",
        "total_tps": total_tps if total_tps is not None else "",
    }


def write_csv(path: Path, rows: List[Dict[str, Any]], fieldnames: List[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Agrega resultados brutos do experimento.")
    parser.add_argument("--raw-dir", required=True, help="Diretório outputs/raw")
    parser.add_argument("--out-dir", required=True, help="Diretório de saída para CSVs agregados")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    raw_dir = Path(args.raw_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    run_dirs = sorted([p for p in raw_dir.iterdir() if p.is_dir()])
    if not run_dirs:
        raise SystemExit(f"Nenhuma execução encontrada em {raw_dir}")

    run_rows = [parse_run(run_dir) for run_dir in run_dirs]
    run_fieldnames = [
        "run_dir",
        "scenario",
        "profile",
        "repetition",
        "http_status",
        "duration_seconds",
        "translation_status",
        "judge_count",
        "correct_votes",
        "incorrect_votes",
        "final_verdict",
        "omission_count",
        "divergence_count",
        "structural_count",
        "translator_ms",
        "total_judging_ms",
        "total_latency_ms",
        "translator_total_tokens",
        "total_tokens",
        "translator_tps",
        "total_tps",
    ]
    write_csv(out_dir / "run_summary.csv", run_rows, run_fieldnames)

    by_scenario_profile: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    for row in run_rows:
        key = (row["scenario"], row["profile"])
        by_scenario_profile[key].append(row)

    scenario_profile_rows: List[Dict[str, Any]] = []
    for (scenario, profile), rows in sorted(by_scenario_profile.items()):
        judge_count = next((as_int(r["judge_count"]) for r in rows if as_int(r["judge_count"]) is not None), None)
        mean_correct_votes = avg(as_float(r["correct_votes"]) for r in rows)
        correct_runs = sum(1 for r in rows if r["final_verdict"] == "correct")
        incorrect_runs = sum(1 for r in rows if r["final_verdict"] == "incorrect")
        dominant_final_verdict = "correct" if correct_runs >= incorrect_runs else "incorrect"

        if judge_count is not None and mean_correct_votes is not None:
            votes_str = f"{mean_correct_votes:.1f}/{judge_count}" if len(rows) > 1 else f"{int(round(mean_correct_votes))}/{judge_count}"
            display_cell = f"{votes_str} ({'C' if dominant_final_verdict == 'correct' else 'I'})"
        else:
            display_cell = dominant_final_verdict

        scenario_profile_rows.append({
            "scenario": scenario,
            "profile": profile,
            "num_runs": len(rows),
            "judge_count": judge_count if judge_count is not None else "",
            "mean_correct_votes": f"{mean_correct_votes:.3f}" if mean_correct_votes is not None else "",
            "correct_runs": correct_runs,
            "incorrect_runs": incorrect_runs,
            "dominant_final_verdict": dominant_final_verdict,
            "mean_total_latency_ms": f"{avg(as_float(r['total_latency_ms']) for r in rows):.3f}" if avg(as_float(r['total_latency_ms']) for r in rows) is not None else "",
            "mean_total_tokens": f"{avg(as_float(r['total_tokens']) for r in rows):.3f}" if avg(as_float(r['total_tokens']) for r in rows) is not None else "",
            "mean_total_tps": f"{avg(as_float(r['total_tps']) for r in rows):.3f}" if avg(as_float(r['total_tps']) for r in rows) is not None else "",
            "display_cell": display_cell,
        })

    scenario_profile_fieldnames = [
        "scenario",
        "profile",
        "num_runs",
        "judge_count",
        "mean_correct_votes",
        "correct_runs",
        "incorrect_runs",
        "dominant_final_verdict",
        "mean_total_latency_ms",
        "mean_total_tokens",
        "mean_total_tps",
        "display_cell",
    ]
    write_csv(out_dir / "scenario_profile_summary.csv", scenario_profile_rows, scenario_profile_fieldnames)

    by_profile: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in scenario_profile_rows:
        by_profile[row["profile"]].append(row)

    profile_rows: List[Dict[str, Any]] = []
    for profile, rows in sorted(by_profile.items()):
        total_cases = len(rows)
        cases_correct = sum(1 for r in rows if r["dominant_final_verdict"] == "correct")
        mean_votes = avg(as_float(r["mean_correct_votes"]) for r in rows)
        mean_latency_ms = avg(as_float(r["mean_total_latency_ms"]) for r in rows)
        mean_tokens = avg(as_float(r["mean_total_tokens"]) for r in rows)
        mean_tps = avg(as_float(r["mean_total_tps"]) for r in rows)
        profile_rows.append({
            "profile": profile,
            "cases_correct": cases_correct,
            "total_cases": total_cases,
            "cases_correct_label": f"{cases_correct}/{total_cases}",
            "mean_correct_votes": f"{mean_votes:.3f}" if mean_votes is not None else "",
            "mean_total_latency_ms": f"{mean_latency_ms:.3f}" if mean_latency_ms is not None else "",
            "mean_total_latency_s": f"{(mean_latency_ms / 1000.0):.3f}" if mean_latency_ms is not None else "",
            "mean_total_tokens": f"{mean_tokens:.3f}" if mean_tokens is not None else "",
            "mean_total_tps": f"{mean_tps:.3f}" if mean_tps is not None else "",
        })

    profile_fieldnames = [
        "profile",
        "cases_correct",
        "total_cases",
        "cases_correct_label",
        "mean_correct_votes",
        "mean_total_latency_ms",
        "mean_total_latency_s",
        "mean_total_tokens",
        "mean_total_tps",
    ]
    write_csv(out_dir / "profile_telemetry_summary.csv", profile_rows, profile_fieldnames)

    print(f"OK: gerado {out_dir / 'run_summary.csv'}")
    print(f"OK: gerado {out_dir / 'scenario_profile_summary.csv'}")
    print(f"OK: gerado {out_dir / 'profile_telemetry_summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
