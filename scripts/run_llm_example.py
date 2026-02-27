from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv

from dsm2cli.schemas import Dsm2CliRequest, ModelSpec
from dsm2cli.service import run_dsm2cli
from dsm2cli.translator.llm_translator import LLMTranslator
from dsm2cli.judge.llm_judge import LLMJudge
from dsm2cli.llm.openai_compatible import OpenAICompatibleClient


# =========================
# Defaults (used only if file doesn't include models AND no CLI flags)
# =========================

DEFAULT_TRANSLATOR_PROVIDER = "openai"
DEFAULT_TRANSLATOR_MODEL = "gpt-5"
DEFAULT_TRANSLATOR_TEMPERATURE = 0.2

DEFAULT_JUDGE_PROVIDER = "deepseek"
DEFAULT_JUDGE_MODEL = "deepseek-chat"
DEFAULT_JUDGE_TEMPERATURE = 0.0
DEFAULT_JUDGES = 1


# =========================
# Helpers
# =========================

def utc_ts_compact() -> str:
    # e.g., 2026-02-12T15-08-52Z
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_dumps_stable(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _json_default(o):
    # datetime -> ISO 8601
    if isinstance(o, datetime):
        return o.isoformat()
    # Path -> string
    if isinstance(o, Path):
        return str(o)
    # fallback: raise
    raise TypeError(f"Object of type {o.__class__.__name__} is not JSON serializable")


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, default=_json_default),
        encoding="utf-8",
    )


def ensure_relative_display(p: Path) -> str:
    try:
        return str(p.relative_to(Path.cwd()))
    except ValueError:
        return str(p)


def load_example(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "device" not in data or "dsm" not in data:
        raise ValueError(f"{path}: Example JSON must contain top-level keys: 'device' and 'dsm'.")
    return data


def iter_json_files(root: Path) -> List[Path]:
    return sorted([p for p in root.rglob("*.json") if p.is_file()])


def compute_run_id(request_dict: Dict[str, Any]) -> Tuple[str, str, str]:
    """
    Returns (run_id, ts, fingerprint8).
    run_id format: <UTC_TS>_<fingerprint8>
    fingerprint = sha256(stable_json(request))
    """
    ts = utc_ts_compact()
    stable = json_dumps_stable(request_dict).encode("utf-8")
    fp = sha256_hex(stable)[:8]
    return f"{ts}_{fp}", ts, fp


def compute_batch_id(
    files: List[Path],
    *,
    translator_provider: Optional[str],
    translator_model: Optional[str],
    judge_provider: Optional[str],
    judge_model: Optional[str],
    judges: Optional[int],
) -> str:
    """
    Batch id is informative; in file-driven batches it may be mixed.
    We use placeholders when CLI flags are not provided.
    """
    ts = utc_ts_compact()

    tp = translator_provider or "file"
    tm = translator_model or "file"
    jp = judge_provider or "file"
    jm = judge_model or "file"
    jn = judges if judges is not None else -1

    file_list = "\n".join(ensure_relative_display(p) for p in files)
    blob = (
        f"{tp}:{tm}\n"
        f"{jp}:{jm}\n"
        f"judges={jn}\n"
        f"{file_list}"
    ).encode("utf-8")
    fp = sha256_hex(blob)[:8]
    return f"{ts}_{tp}-{tm}__{jp}-{jm}_j{jn}_{fp}"


def truthy_env(name: str, default: str = "0") -> bool:
    v = os.getenv(name, default).strip().lower()
    return v in ("1", "true", "yes", "on")


def get_log_dir() -> Optional[Path]:
    """
    Logging defaults ON:
    - If DSM2CLI_DISABLE_LOGS is truthy => None
    - Else use DSM2CLI_LOG_DIR (default 'logs')
    - If DSM2CLI_LOG_DIR is empty => None
    """
    if truthy_env("DSM2CLI_DISABLE_LOGS", "0"):
        return None

    v = os.getenv("DSM2CLI_LOG_DIR", "logs")
    if v is None or v.strip() == "":
        return None
    return Path(v.strip())


def make_request(
    *,
    device: dict,
    dsm: dict,
    translator_provider: str,
    translator_model: str,
    translator_temperature: Optional[float],
    judge_provider: str,
    judge_model: str,
    judge_temperature: Optional[float],
    judges: int,
) -> Dsm2CliRequest:
    translator_params = {}
    if translator_temperature is not None:
        translator_params["temperature"] = translator_temperature

    judge_params = {}
    if judge_temperature is not None:
        judge_params["temperature"] = judge_temperature

    return Dsm2CliRequest(
        device=device,
        dsm=dsm,
        translator=ModelSpec(
            role="translator",
            provider=translator_provider,
            model=translator_model,
            params=translator_params,
        ),
        judges=[
            ModelSpec(
                role=f"judge{i}",
                provider=judge_provider,
                model=judge_model,
                params=judge_params,
            )
            for i in range(1, judges + 1)
        ],
    )


def _has_models_in_file(data: dict) -> bool:
    # If the file includes model specs, treat it as a full execution request.
    return isinstance(data.get("translator"), dict) or isinstance(data.get("judges"), list)


def make_request_from_example_and_args(data: dict, args: argparse.Namespace) -> Dsm2CliRequest:
    """
    Build request honoring the JSON file content (full execution request) if present.

    Precedence rules:
    - If CLI flag is provided -> override values from the file.
    - Else, if the file has values -> use the file.
    - Else -> use defaults.
    """
    req_data = copy.deepcopy(data)

    # ---- translator ----
    tr = req_data.get("translator")
    if not isinstance(tr, dict):
        tr = {}

    tr.setdefault("role", "translator")
    tr.setdefault("params", {})

    tr_provider = args.translator_provider or tr.get("provider") or DEFAULT_TRANSLATOR_PROVIDER
    tr_model = args.translator_model or tr.get("model") or DEFAULT_TRANSLATOR_MODEL
    tr["provider"] = tr_provider
    tr["model"] = tr_model

    if args.translator_temperature is not None:
        tr["params"]["temperature"] = args.translator_temperature
    else:
        tr["params"].setdefault("temperature", DEFAULT_TRANSLATOR_TEMPERATURE)

    req_data["translator"] = tr

    # ---- judges ----
    file_judges = req_data.get("judges")
    if not isinstance(file_judges, list):
        file_judges = []

    judge_override = any(
        x is not None
        for x in [args.judges, args.judge_provider, args.judge_model, args.judge_temperature]
    )

    if judge_override or not file_judges:
        n = args.judges if args.judges is not None else (len(file_judges) if file_judges else DEFAULT_JUDGES)
        jp = args.judge_provider or DEFAULT_JUDGE_PROVIDER
        jm = args.judge_model or DEFAULT_JUDGE_MODEL
        jt = args.judge_temperature if args.judge_temperature is not None else DEFAULT_JUDGE_TEMPERATURE

        req_data["judges"] = [
            {
                "role": f"judge{i}",
                "provider": jp,
                "model": jm,
                "params": {"temperature": jt},
            }
            for i in range(1, n + 1)
        ]
    else:
        normalized = []
        for i, j in enumerate(file_judges, start=1):
            if not isinstance(j, dict):
                continue
            jj = dict(j)
            jj.setdefault("role", f"judge{i}")
            jj.setdefault("params", {})
            jj["params"].setdefault("temperature", DEFAULT_JUDGE_TEMPERATURE)
            normalized.append(jj)
        req_data["judges"] = normalized

    return Dsm2CliRequest.model_validate(req_data)


def extract_verdict_from_response(resp: Dict[str, Any]) -> Optional[str]:
    """
    We don't have an explicit overall label. Use counts if summary exists.
    Returns 'correct' or 'incorrect' or None.
    """
    summary = resp.get("summary")
    if not summary:
        return None
    c = summary.get("correct", {}).get("count", 0)
    ic = summary.get("incorrect", {}).get("count", 0)
    if c == ic:
        # tie shouldn't happen for odd judge counts, but handle anyway
        return "correct" if c > 0 else None
    return "correct" if c > ic else "incorrect"


def build_run_artifacts(
    *,
    source_path: Path,
    request: Dsm2CliRequest,
    response: Dict[str, Any],
    run_id: str,
    ts_utc: str,
    fp8: str,
) -> Dict[str, Any]:
    req_dict = request.model_dump()
    dsm_stable = json_dumps_stable(req_dict.get("dsm", {})).encode("utf-8")
    req_stable = json_dumps_stable(req_dict).encode("utf-8")

    meta = {
        "run_id": run_id,
        "created_at_utc": ts_utc,
        "source_path": ensure_relative_display(source_path),
        "fingerprint8": fp8,
        "dsm_sha256": sha256_hex(dsm_stable),
        "request_sha256": sha256_hex(req_stable),
        "translator": {
            "provider": req_dict.get("translator", {}).get("provider"),
            "model": req_dict.get("translator", {}).get("model"),
            "params": req_dict.get("translator", {}).get("params", {}),
        },
        "judges": [
            {
                "role": j.get("role"),
                "provider": j.get("provider"),
                "model": j.get("model"),
                "params": j.get("params", {}),
            }
            for j in req_dict.get("judges", []) or []
        ],
    }

    verdict = extract_verdict_from_response(response)
    translation_status = response.get("translation", {}).get("status")

    summary_obj = {
        "translation_status": translation_status,
        "verdict": verdict,
        "summary": response.get("summary"),
    }

    timing_obj = response.get("timing_ms")

    return {
        "meta.json": meta,
        "request.json": req_dict,
        "response.json": response,
        "summary.json": summary_obj,
        "timing.json": timing_obj,
    }


# =========================
# Logging (runs + batches)
# =========================

@dataclass
class RunRecord:
    run_id: str
    source_path: str
    run_dir: str
    translation_status: str
    verdict: Optional[str]
    translator_ms: Optional[int]
    total_judging_ms: Optional[int]
    translator_provider: str
    translator_model: str
    judge_provider: str
    judge_model: str
    judges: int
    omission: int
    divergence: int
    structural: int


def record_from_response(
    *,
    run_id: str,
    source_path: Path,
    run_dir: Path,
    request: Dsm2CliRequest,
    response: Dict[str, Any],
) -> RunRecord:
    verdict = extract_verdict_from_response(response)
    translation_status = response.get("translation", {}).get("status", "unknown")

    timing = response.get("timing_ms") or {}
    translator_ms = timing.get("translator")
    total_judging_ms = timing.get("total_judging")

    req = request.model_dump()
    tr = req.get("translator", {}) or {}
    j0 = (req.get("judges", []) or [{}])[0] or {}

    incorrect_types = (response.get("summary") or {}).get("incorrect_types") or {}

    omission = int((incorrect_types.get("omission") or {}).get("count", 0))
    divergence = int((incorrect_types.get("divergence") or {}).get("count", 0))
    structural = int((incorrect_types.get("structural") or {}).get("count", 0))

    return RunRecord(
        run_id=run_id,
        source_path=ensure_relative_display(source_path),
        run_dir=ensure_relative_display(run_dir),
        translation_status=str(translation_status),
        verdict=verdict,
        translator_ms=translator_ms,
        total_judging_ms=total_judging_ms,
        translator_provider=str(tr.get("provider") or ""),
        translator_model=str(tr.get("model") or ""),
        judge_provider=str(j0.get("provider") or ""),
        judge_model=str(j0.get("model") or ""),
        judges=len(req.get("judges", []) or []),
        omission=omission,
        divergence=divergence,
        structural=structural,
    )


def write_batch_outputs(batch_dir: Path, records: List[RunRecord]) -> None:
    batch_dir.mkdir(parents=True, exist_ok=True)

    # JSON summary
    batch_summary = {
        "total": len(records),
        "translation_ok": sum(1 for r in records if r.translation_status == "ok"),
        "translation_unsupported": sum(1 for r in records if r.translation_status != "ok"),
        "verdict_correct": sum(1 for r in records if r.verdict == "correct"),
        "verdict_incorrect": sum(1 for r in records if r.verdict == "incorrect"),
        "runs": [
            {
                "run_id": r.run_id,
                "source_path": r.source_path,
                "run_dir": r.run_dir,
                "translation_status": r.translation_status,
                "verdict": r.verdict,
                "translator_ms": r.translator_ms,
                "total_judging_ms": r.total_judging_ms,
                "incorrect_types": {
                    "omission": r.omission,
                    "divergence": r.divergence,
                    "structural": r.structural,
                },
                "translator": {"provider": r.translator_provider, "model": r.translator_model},
                "judge": {"provider": r.judge_provider, "model": r.judge_model},
                "judges": r.judges,
            }
            for r in records
        ],
    }
    write_json(batch_dir / "batch_summary.json", batch_summary)

    # Manifest (just pointers)
    manifest = [{"run_id": r.run_id, "run_dir": r.run_dir, "source_path": r.source_path} for r in records]
    write_json(batch_dir / "manifest.json", manifest)

    # CSV summary
    csv_path = batch_dir / "batch_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "run_id",
            "source_path",
            "run_dir",
            "translation_status",
            "verdict",
            "translator_provider",
            "translator_model",
            "judge_provider",
            "judge_model",
            "judges",
            "translator_ms",
            "total_judging_ms",
            "omission",
            "divergence",
            "structural",
        ])
        for r in records:
            w.writerow([
                r.run_id,
                r.source_path,
                r.run_dir,
                r.translation_status,
                r.verdict or "",
                r.translator_provider,
                r.translator_model,
                r.judge_provider,
                r.judge_model,
                r.judges,
                r.translator_ms if r.translator_ms is not None else "",
                r.total_judging_ms if r.total_judging_ms is not None else "",
                r.omission,
                r.divergence,
                r.structural,
            ])


# =========================
# Execution
# =========================

def run_one(
    example_path: Path,
    *,
    translator: LLMTranslator,
    judge: LLMJudge,
    args: argparse.Namespace,
    log_dir: Optional[Path],
) -> Tuple[bool, dict, Optional[RunRecord]]:
    """
    Returns (translation_ok, response_dict, run_record).
    translation_ok=True means translation.status == "ok".
    """
    data = load_example(example_path)

    # Honor model specs from the file if present; otherwise fill defaults.
    req = make_request_from_example_and_args(data, args)

    resp_model = run_dsm2cli(req, translator=translator, judge=judge)
    resp_dict = resp_model.model_dump(mode="json")
    translation_ok = resp_model.translation.status == "ok"

    # ---- Logging per pipeline run (default ON) ----
    run_record: Optional[RunRecord] = None
    if log_dir is not None:
        req_dict = req.model_dump()
        run_id, ts_utc, fp8 = compute_run_id(req_dict)
        run_dir = log_dir / "runs" / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        artifacts = build_run_artifacts(
            source_path=example_path,
            request=req,
            response=resp_dict,
            run_id=run_id,
            ts_utc=ts_utc,
            fp8=fp8,
        )
        for filename, obj in artifacts.items():
            write_json(run_dir / filename, obj)

        run_record = record_from_response(
            run_id=run_id,
            source_path=example_path,
            run_dir=run_dir,
            request=req,
            response=resp_dict,
        )

    return translation_ok, resp_dict, run_record


# =========================
# Presets (profiles + pipelines)
# =========================

DEFAULT_PROFILES_DIR = Path("examples/llm_profiles")
DEFAULT_PIPELINES_DIR = Path("examples/pipelines")


def _resolve_json_ref(ref: str, base_dir: Path) -> Path:
    """
    Resolve 'ref' to a .json path.
    - If ref is an existing file path, use it.
    - Else, try base_dir/<ref> and base_dir/<ref>.json
    """
    p = Path(ref)
    if p.is_file():
        return p

    cand1 = base_dir / ref
    if cand1.is_file():
        return cand1

    cand2 = base_dir / (ref if ref.endswith(".json") else f"{ref}.json")
    if cand2.is_file():
        return cand2

    raise FileNotFoundError(f"Could not resolve preset '{ref}' under {base_dir}")


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def apply_pipeline_and_profiles_to_args(args: argparse.Namespace) -> None:
    """
    Applies pipeline/profile presets by filling args.* fields ONLY if they are None.

    Precedence (highest -> lowest):
      1) explicit flags (--translator-provider, --judge-model, etc.)
      2) presets (--pipeline / --translator-profile / --judge-profile)
      3) file content (translator/judges inside the request JSON)
      4) script defaults
    """
    profiles_dir = Path(getattr(args, "profiles_dir", None) or DEFAULT_PROFILES_DIR)
    pipelines_dir = DEFAULT_PIPELINES_DIR

    # ---- pipeline ----
    if getattr(args, "pipeline", None):
        pipe_path = _resolve_json_ref(args.pipeline, pipelines_dir)
        pipe = _load_json(pipe_path)

        if getattr(args, "translator_profile", None) is None and pipe.get("translator_profile"):
            args.translator_profile = pipe["translator_profile"]
        if getattr(args, "judge_profile", None) is None and pipe.get("judge_profile"):
            args.judge_profile = pipe["judge_profile"]
        if getattr(args, "judges", None) is None and pipe.get("judges") is not None:
            args.judges = int(pipe["judges"])

    # ---- translator profile ----
    if getattr(args, "translator_profile", None):
        tr_path = _resolve_json_ref(args.translator_profile, profiles_dir)
        tr = _load_json(tr_path)

        if getattr(args, "translator_provider", None) is None and tr.get("provider"):
            args.translator_provider = tr["provider"]
        if getattr(args, "translator_model", None) is None and tr.get("model"):
            args.translator_model = tr["model"]

        temp = (tr.get("params") or {}).get("temperature")
        if getattr(args, "translator_temperature", None) is None and temp is not None:
            args.translator_temperature = float(temp)

    # ---- judge profile ----
    if getattr(args, "judge_profile", None):
        j_path = _resolve_json_ref(args.judge_profile, profiles_dir)
        jd = _load_json(j_path)

        if getattr(args, "judge_provider", None) is None and jd.get("provider"):
            args.judge_provider = jd["provider"]
        if getattr(args, "judge_model", None) is None and jd.get("model"):
            args.judge_model = jd["model"]

        temp = (jd.get("params") or {}).get("temperature")
        if getattr(args, "judge_temperature", None) is None and temp is not None:
            args.judge_temperature = float(temp)


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Run dsm2cli flow using real LLM providers.")
    parser.add_argument("example_path", nargs="?", help="Path to one JSON example/request file")

    # Batch mode
    parser.add_argument("--batch-dsm-dir", default=None, help="Run all *.json under this directory (recursive)")
    parser.add_argument("--print-each", action="store_true", help="Print each full response JSON to stdout (batch mode can be verbose)")

    # Optional logging overrides (default comes from .env / logs/)
    parser.add_argument("--no-logs", action="store_true", help="Disable logs even if enabled by .env")
    parser.add_argument("--log-dir", default=None, help="Override log dir (default from DSM2CLI_LOG_DIR, usually 'logs')")

    # LLM configs (defaults None => only override values from the file if the flag is explicitly passed)
    # Presets (optional)
    parser.add_argument("--pipeline", default=None, help="Pipeline preset (name or path) under examples/pipelines/")
    parser.add_argument("--translator-profile", default=None, help="Translator profile (name or path) under examples/llm_profiles/")
    parser.add_argument("--judge-profile", default=None, help="Judge profile (name or path) under examples/llm_profiles/")
    parser.add_argument("--profiles-dir", default=None, help="Override profiles dir (default: examples/llm_profiles)")

    parser.add_argument("--translator-provider", default=None, help="Translator provider (overrides file)")
    parser.add_argument("--translator-model", default=None, help="Translator model (overrides file)")
    parser.add_argument("--judge-provider", default=None, help="Judge provider (overrides file)")
    parser.add_argument("--judge-model", default=None, help="Judge model (overrides file)")
    parser.add_argument("--judges", type=int, default=None, help="Number of judges (overrides file)")

    # Params
    parser.add_argument("--translator-temperature", type=float, default=None, help="Translator temperature (overrides file)")
    parser.add_argument("--judge-temperature", type=float, default=None, help="Judge temperature (overrides file)")
    parser.add_argument("--max-tokens", type=int, default=None, help="Optional max_tokens for both roles")

    args = parser.parse_args()

    # Apply presets (pipeline/profile) by filling args.* only when None
    apply_pipeline_and_profiles_to_args(args)

    if not args.example_path and not args.batch_dsm_dir:
        parser.error("Provide either example_path OR --batch-dsm-dir.")

    # Determine effective log dir (default ON)
    log_dir: Optional[Path]
    if args.no_logs:
        log_dir = None
    elif args.log_dir:
        log_dir = Path(args.log_dir)
    else:
        log_dir = get_log_dir()

    llm_client = OpenAICompatibleClient()
    translator = LLMTranslator(llm_client=llm_client, max_tokens=args.max_tokens)
    judge = LLMJudge(llm_client=llm_client, max_tokens=args.max_tokens)

    # ---- Single mode ----
    if args.example_path and not args.batch_dsm_dir:
        example_path = Path(args.example_path)
        ok, resp, run_record = run_one(
            example_path,
            translator=translator,
            judge=judge,
            args=args,
            log_dir=log_dir,
        )
        print(json.dumps(resp, indent=2, ensure_ascii=False))

        if log_dir is not None and run_record is not None:
            print(f"\n[logs] run saved under: {run_record.run_dir}")

        return 0 if ok else 2

    # ---- Batch mode ----
    root = Path(args.batch_dsm_dir)
    files = iter_json_files(root)
    if not files:
        print(f"No .json files found under: {root}")
        return 1

    records: List[RunRecord] = []

    total = 0
    ok_count = 0
    fail_count = 0

    for p in files:
        total += 1
        ok, resp, run_record = run_one(
            p,
            translator=translator,
            judge=judge,
            args=args,
            log_dir=log_dir,
        )

        if ok:
            ok_count += 1
        else:
            fail_count += 1

        if run_record is not None:
            records.append(run_record)

        if args.print_each:
            print(json.dumps(resp, indent=2, ensure_ascii=False))
        else:
            status = resp.get("translation", {}).get("status", "unknown")
            verdict = extract_verdict_from_response(resp)
            print(f"[{total:02d}/{len(files):02d}] {p} :: translation={status}" + (f" :: verdict={verdict}" if verdict else ""))

    print("\n=== Batch summary ===")
    print(f"Total: {total}")
    print(f"Translation OK: {ok_count}")
    print(f"Translation unsupported: {fail_count}")

    # Batch logs (manifest + summary) only if logs enabled
    if log_dir is not None:
        batch_id = compute_batch_id(
            files,
            translator_provider=args.translator_provider,
            translator_model=args.translator_model,
            judge_provider=args.judge_provider,
            judge_model=args.judge_model,
            judges=args.judges,
        )
        batch_dir = log_dir / "batches" / batch_id
        write_batch_outputs(batch_dir, records)
        print(f"[logs] batch saved under: {batch_dir}")

    return 0 if fail_count == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())