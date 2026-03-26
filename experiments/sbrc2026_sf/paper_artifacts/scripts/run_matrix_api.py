#!/usr/bin/env python3
from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Mapping, Tuple


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def utc_now_slug() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def read_manifest(path: Path) -> Dict[str, Any]:
    data = load_json(path)
    for key in ("api_url", "profiles", "scenarios"):
        if key not in data:
            raise ValueError(f"Manifesto inválido: campo ausente '{key}'")
    data.setdefault("timeout_seconds", 900)
    data.setdefault("repetitions", 1)
    return data


def make_request_payload(scenario: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "device": scenario["device"],
        "dsm": scenario["dsm"],
        "translator": profile["translator"],
        "judges": profile["judges"],
    }


def infer_final_verdict(response: Dict[str, Any]) -> str:
    summary = response.get("summary") or {}
    policy = response.get("policy") or {}
    correct = ((summary.get("correct") or {}).get("count"))
    threshold = policy.get("majority_threshold")
    if isinstance(correct, int) and isinstance(threshold, int):
        return "correct" if correct >= threshold else "incorrect"

    votes = response.get("votes") or []
    if votes:
        correct_votes = sum(1 for v in votes if v.get("verdict") == "correct")
        threshold = (len(votes) // 2) + 1
        return "correct" if correct_votes >= threshold else "incorrect"

    return "unknown"


def extract_brief(response: Dict[str, Any]) -> str:
    translation = response.get("translation") or {}
    summary = response.get("summary") or {}
    policy = response.get("policy") or {}
    status = translation.get("status", "unknown")
    correct = ((summary.get("correct") or {}).get("count"))
    judge_count = policy.get("judge_count")
    verdict = infer_final_verdict(response)

    if correct is None or judge_count is None:
        return f"translation_status={status} final_verdict={verdict}"
    return f"translation_status={status} votes={correct}/{judge_count} final_verdict={verdict}"


def post_json(api_url: str, payload: Dict[str, Any], timeout_seconds: int) -> Tuple[int, Dict[str, Any], str, Dict[str, str]]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            raw_body = resp.read().decode("utf-8", errors="replace")
            return resp.getcode(), json.loads(raw_body), raw_body, dict(resp.headers.items())
    except urllib.error.HTTPError as e:
        raw_body = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw_body)
        except json.JSONDecodeError:
            parsed = {"raw_body": raw_body}
        return e.code, parsed, raw_body, dict(e.headers.items())


def should_retry_status(http_status: int) -> bool:
    return http_status == 429 or 500 <= http_status < 600


def compute_sleep_seconds(attempt: int, headers: Mapping[str, str], base_sleep: float) -> float:
    retry_after = headers.get("Retry-After") or headers.get("retry-after")
    if retry_after is not None:
        try:
            return max(base_sleep, float(retry_after))
        except ValueError:
            pass
    return base_sleep * attempt


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Executa a matriz do experimento via API /v1/translate.")
    parser.add_argument("--manifest", required=True, help="Caminho para o manifesto JSON.")
    parser.add_argument("--sleep-between", type=float, default=2.0, help="Pausa entre execuções bem-sucedidas. Padrão: 2s.")
    parser.add_argument("--max-attempts", type=int, default=3, help="Número máximo de tentativas por execução. Padrão: 3.")
    parser.add_argument("--retry-backoff", type=float, default=10.0, help="Backoff base, em segundos, para 429/5xx. Padrão: 10s.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest_path = Path(args.manifest).resolve()
    exp_root = manifest_path.parent.parent
    profiles_dir = exp_root / "profiles"
    scenarios_dir = exp_root / "scenarios"
    outputs_raw_dir = exp_root / "outputs" / "raw"

    manifest = read_manifest(manifest_path)
    api_url = str(manifest["api_url"])
    timeout_seconds = int(manifest["timeout_seconds"])
    repetitions = int(manifest["repetitions"])
    profile_files = list(manifest["profiles"])
    scenario_files = list(manifest["scenarios"])

    max_attempts = max(1, int(args.max_attempts))
    sleep_between = max(0.0, float(args.sleep_between))
    retry_backoff = max(0.0, float(args.retry_backoff))

    combos = list(itertools.product(scenario_files, profile_files, range(1, repetitions + 1)))
    total = len(combos)

    print("=" * 88)
    print("DSM2CLI SBRC 2026 - execução da matriz via API")
    print(f"Manifesto        : {manifest_path}")
    print(f"API URL          : {api_url}")
    print(f"Timeout          : {timeout_seconds}s")
    print(f"Cenários         : {len(scenario_files)}")
    print(f"Perfis           : {len(profile_files)}")
    print(f"Repetições       : {repetitions}")
    print(f"Execuções totais : {total}")
    print(f"Sleep between    : {sleep_between}s")
    print(f"Max attempts     : {max_attempts}")
    print(f"Retry backoff    : {retry_backoff}s")
    print("=" * 88)
    sys.stdout.flush()

    overall_start = time.perf_counter()
    success = 0
    failure = 0

    for index, (scenario_file, profile_file, repetition) in enumerate(combos, start=1):
        scenario_path = scenarios_dir / scenario_file
        profile_path = profiles_dir / profile_file
        scenario = load_json(scenario_path)
        profile = load_json(profile_path)
        payload = make_request_payload(scenario, profile)

        scenario_name = scenario_path.stem
        profile_name = profile_path.stem
        run_slug = f"{utc_now_slug()}__{scenario_name}__{profile_name}__r{repetition}"
        run_dir = outputs_raw_dir / run_slug
        run_dir.mkdir(parents=True, exist_ok=True)

        print(f"[{index:02d}/{total:02d}] START scenario={scenario_name} profile={profile_name} repetition={repetition}")
        sys.stdout.flush()

        dump_json(run_dir / "request.json", payload)
        started_at = datetime.now(timezone.utc).isoformat()

        metadata = {
            "scenario": scenario_name,
            "profile": profile_name,
            "repetition": repetition,
            "api_url": api_url,
            "started_at": started_at,
            "timeout_seconds": timeout_seconds,
            "max_attempts": max_attempts,
            "sleep_between_seconds": sleep_between,
            "retry_backoff_seconds": retry_backoff,
        }

        for attempt in range(1, max_attempts + 1):
            req_start = time.perf_counter()
            try:
                http_status, response_json, raw_body, headers = post_json(api_url, payload, timeout_seconds)
                req_elapsed = time.perf_counter() - req_start
                total_elapsed = time.perf_counter() - overall_start

                metadata.update({
                    "finished_at": datetime.now(timezone.utc).isoformat(),
                    "duration_seconds": round(req_elapsed, 3),
                    "http_status": http_status,
                    "attempt": attempt,
                })

                dump_json(run_dir / "response.json", response_json)
                (run_dir / "response.raw.json").write_text(raw_body, encoding="utf-8")

                brief = extract_brief(response_json)
                if 200 <= http_status < 300:
                    success += 1
                    print(
                        f"[{index:02d}/{total:02d}] DONE  scenario={scenario_name} profile={profile_name} "
                        f"repetition={repetition} attempt={attempt}/{max_attempts} http={http_status} {brief} "
                        f"elapsed_request={req_elapsed:.1f}s elapsed_total={total_elapsed:.1f}s"
                    )
                    if sleep_between > 0:
                        time.sleep(sleep_between)
                    break

                if attempt < max_attempts and should_retry_status(http_status):
                    sleep_s = compute_sleep_seconds(attempt, headers, retry_backoff)
                    print(
                        f"[{index:02d}/{total:02d}] RETRY scenario={scenario_name} profile={profile_name} "
                        f"repetition={repetition} attempt={attempt}/{max_attempts} http={http_status} sleep={sleep_s:.1f}s"
                    )
                    sys.stdout.flush()
                    time.sleep(sleep_s)
                    continue

                failure += 1
                print(
                    f"[{index:02d}/{total:02d}] FAIL  scenario={scenario_name} profile={profile_name} "
                    f"repetition={repetition} attempt={attempt}/{max_attempts} http={http_status} {brief} "
                    f"elapsed_request={req_elapsed:.1f}s elapsed_total={total_elapsed:.1f}s"
                )
                break

            except Exception as exc:  # noqa: BLE001
                req_elapsed = time.perf_counter() - req_start
                total_elapsed = time.perf_counter() - overall_start

                metadata.update({
                    "finished_at": datetime.now(timezone.utc).isoformat(),
                    "duration_seconds": round(req_elapsed, 3),
                    "http_status": None,
                    "attempt": attempt,
                    "exception_type": type(exc).__name__,
                    "exception_message": str(exc),
                })

                dump_json(run_dir / "response.json", {"error": {"type": type(exc).__name__, "message": str(exc)}})

                if attempt < max_attempts:
                    sleep_s = retry_backoff * attempt
                    print(
                        f"[{index:02d}/{total:02d}] RETRY scenario={scenario_name} profile={profile_name} "
                        f"repetition={repetition} attempt={attempt}/{max_attempts} exception={type(exc).__name__}: {exc} sleep={sleep_s:.1f}s"
                    )
                    sys.stdout.flush()
                    time.sleep(sleep_s)
                    continue

                failure += 1
                print(
                    f"[{index:02d}/{total:02d}] ERROR scenario={scenario_name} profile={profile_name} "
                    f"repetition={repetition} attempt={attempt}/{max_attempts} exception={type(exc).__name__}: {exc} "
                    f"elapsed_request={req_elapsed:.1f}s elapsed_total={total_elapsed:.1f}s"
                )
                break

        dump_json(run_dir / "metadata.json", metadata)
        sys.stdout.flush()

    grand_total = time.perf_counter() - overall_start
    print("=" * 88)
    print("Execução concluída")
    print(f"Sucessos         : {success}")
    print(f"Falhas           : {failure}")
    print(f"Tempo total      : {grand_total:.1f}s")
    print(f"Saída bruta em   : {outputs_raw_dir}")
    print("=" * 88)
    return 0 if failure == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
