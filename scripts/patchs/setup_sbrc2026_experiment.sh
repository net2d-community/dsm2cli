#!/usr/bin/env bash
set -euo pipefail

BASE="experiments/sbrc2026_sf"

mkdir -p \
  "$BASE/profiles" \
  "$BASE/scenarios" \
  "$BASE/manifests" \
  "$BASE/scripts" \
  "$BASE/outputs/raw" \
  "$BASE/outputs/aggregated" \
  "$BASE/outputs/tables" \
  "$BASE/notebooks"

python3 - <<'PY'
from pathlib import Path

gitignore = Path(".gitignore")
existing = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""

entries = [
    "# SBRC 2026 experiment artifacts",
    "experiments/sbrc2026_sf/outputs/raw/",
    "experiments/sbrc2026_sf/notebooks/.ipynb_checkpoints/",
]

missing = [e for e in entries if e not in existing]
if missing:
    with gitignore.open("a", encoding="utf-8") as f:
        if existing and not existing.endswith("\n"):
            f.write("\n")
        f.write("\n")
        for e in missing:
            f.write(e + "\n")
PY

cat > "$BASE/README.md" <<'EOF'
# SBRC 2026 – Experimento do Salão de Ferramentas

Estrutura para executar e agregar o experimento do artigo do dsm2cli usando a API `/v1/translate`.

## Estrutura

- `profiles/`: perfis P1..P4 (tradutor + 4 juízes)
- `scenarios/`: seis cenários (UC1..UC3 × Cisco/Huawei)
- `manifests/`: matriz declarativa do experimento
- `scripts/`: execução, agregação e geração de tabelas
- `outputs/raw/`: requests/responses brutos por execução
- `outputs/aggregated/`: CSVs agregados
- `outputs/tables/`: tabelas CSV e LaTeX

## Uso

Suba a API:

```bash
docker compose up --build
```

Execute uma rodada completa da matriz:

```bash
python3 experiments/sbrc2026_sf/scripts/run_matrix_api.py \
  --manifest experiments/sbrc2026_sf/manifests/matrix.json
```

Agregue os resultados:

```bash
python3 experiments/sbrc2026_sf/scripts/aggregate_results.py \
  --raw-dir experiments/sbrc2026_sf/outputs/raw \
  --out-dir experiments/sbrc2026_sf/outputs/aggregated
```

Gere as tabelas:

```bash
python3 experiments/sbrc2026_sf/scripts/build_tables.py \
  --aggregated-dir experiments/sbrc2026_sf/outputs/aggregated \
  --out-dir experiments/sbrc2026_sf/outputs/tables
```

## Repetições

O manifesto nasce com `repetitions = 1` para a primeira rodada completa.
Depois, altere para `3` em `manifests/matrix.json`.
EOF

cat > "$BASE/profiles/p1_openai_4judges.json" <<'EOF'
{
  "name": "P1",
  "translator": {
    "role": "translator",
    "provider": "openai",
    "model": "gpt-5",
    "params": { "temperature": 0.2 }
  },
  "judges": [
    {
      "role": "judge_openai",
      "provider": "openai",
      "model": "gpt-5",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_deepseek",
      "provider": "deepseek",
      "model": "deepseek-chat",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_gemini",
      "provider": "gemini",
      "model": "gemini-2.5-flash",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_xai",
      "provider": "xai",
      "model": "grok-3",
      "params": { "temperature": 0.0 }
    }
  ]
}
EOF

cat > "$BASE/profiles/p2_deepseek_4judges.json" <<'EOF'
{
  "name": "P2",
  "translator": {
    "role": "translator",
    "provider": "deepseek",
    "model": "deepseek-chat",
    "params": { "temperature": 0.2 }
  },
  "judges": [
    {
      "role": "judge_openai",
      "provider": "openai",
      "model": "gpt-5",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_deepseek",
      "provider": "deepseek",
      "model": "deepseek-chat",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_gemini",
      "provider": "gemini",
      "model": "gemini-2.5-flash",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_xai",
      "provider": "xai",
      "model": "grok-3",
      "params": { "temperature": 0.0 }
    }
  ]
}
EOF

cat > "$BASE/profiles/p3_gemini_4judges.json" <<'EOF'
{
  "name": "P3",
  "translator": {
    "role": "translator",
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "params": { "temperature": 0.2 }
  },
  "judges": [
    {
      "role": "judge_openai",
      "provider": "openai",
      "model": "gpt-5",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_deepseek",
      "provider": "deepseek",
      "model": "deepseek-chat",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_gemini",
      "provider": "gemini",
      "model": "gemini-2.5-flash",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_xai",
      "provider": "xai",
      "model": "grok-3",
      "params": { "temperature": 0.0 }
    }
  ]
}
EOF

cat > "$BASE/profiles/p4_xai_4judges.json" <<'EOF'
{
  "name": "P4",
  "translator": {
    "role": "translator",
    "provider": "xai",
    "model": "grok-3",
    "params": { "temperature": 0.2 }
  },
  "judges": [
    {
      "role": "judge_openai",
      "provider": "openai",
      "model": "gpt-5",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_deepseek",
      "provider": "deepseek",
      "model": "deepseek-chat",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_gemini",
      "provider": "gemini",
      "model": "gemini-2.5-flash",
      "params": { "temperature": 0.0 }
    },
    {
      "role": "judge_xai",
      "provider": "xai",
      "model": "grok-3",
      "params": { "temperature": 0.0 }
    }
  ]
}
EOF

cat > "$BASE/scenarios/cisco_uc1.json" <<'EOF'
{
  "device": {
    "manufacturer": "Cisco",
    "model": "2960G-48TC-L",
    "platform": "IOS 15.2(1)E2",
    "name": "sw-cisco-01"
  },
  "dsm": {
    "interface": {
      "name": "GigabitEthernet1/0/2",
      "description": "host-access experimento",
      "mode": "access",
      "enabled": true,
      "untagged_vlan": { "vid": 20, "name": "experimento" }
    }
  }
}
EOF

cat > "$BASE/scenarios/cisco_uc2.json" <<'EOF'
{
  "device": {
    "manufacturer": "Cisco",
    "model": "2960G-48TC-L",
    "platform": "IOS 15.2(1)E2",
    "name": "sw-cisco-01"
  },
  "dsm": {
    "interface": {
      "name": "GigabitEthernet1/0/1",
      "description": "lab-ger trunk",
      "mode": "tagged",
      "enabled": true,
      "tagged_vlans": [
        { "vid": 20, "name": "experimento" },
        { "vid": 99, "name": "laboratorio" }
      ],
      "untagged_vlan": { "vid": 10, "name": "gerencia" }
    }
  }
}
EOF

cat > "$BASE/scenarios/cisco_uc3.json" <<'EOF'
{
  "device": {
    "manufacturer": "Cisco",
    "model": "2960G-48TC-L",
    "platform": "IOS 15.2(1)E2",
    "name": "sw-cisco-01"
  },
  "dsm": {
    "interface": {
      "name": "Vlan10",
      "description": "gateway gerencia",
      "enabled": true,
      "ipv4": {
        "address": "192.168.10.1",
        "prefix_length": 24
      }
    }
  }
}
EOF

cat > "$BASE/scenarios/huawei_uc1.json" <<'EOF'
{
  "device": {
    "manufacturer": "Huawei",
    "model": "S5735-L48T4X-A1",
    "platform": "VRP 8 YunShan V600R024C00SPC500",
    "name": "sw-huawei-01"
  },
  "dsm": {
    "interface": {
      "name": "GigabitEthernet0/0/2",
      "description": "host-access experimento",
      "mode": "access",
      "enabled": true,
      "untagged_vlan": { "vid": 20, "name": "experimento" }
    }
  }
}
EOF

cat > "$BASE/scenarios/huawei_uc2.json" <<'EOF'
{
  "device": {
    "manufacturer": "Huawei",
    "model": "S5735-L48T4X-A1",
    "platform": "VRP 8 YunShan V600R024C00SPC500",
    "name": "sw-huawei-01"
  },
  "dsm": {
    "interface": {
      "name": "GigabitEthernet0/0/1",
      "description": "lab-ger trunk",
      "mode": "tagged",
      "enabled": true,
      "tagged_vlans": [
        { "vid": 20, "name": "experimento" },
        { "vid": 99, "name": "laboratorio" }
      ],
      "untagged_vlan": { "vid": 10, "name": "gerencia" }
    }
  }
}
EOF

cat > "$BASE/scenarios/huawei_uc3.json" <<'EOF'
{
  "device": {
    "manufacturer": "Huawei",
    "model": "S5735-L48T4X-A1",
    "platform": "VRP 8 YunShan V600R024C00SPC500",
    "name": "sw-huawei-01"
  },
  "dsm": {
    "interface": {
      "name": "Vlanif10",
      "description": "gateway gerencia",
      "enabled": true,
      "ipv4": {
        "address": "192.168.10.1",
        "prefix_length": 24
      }
    }
  }
}
EOF

cat > "$BASE/manifests/matrix.json" <<'EOF'
{
  "api_url": "http://localhost:8000/v1/translate",
  "timeout_seconds": 900,
  "repetitions": 1,
  "profiles": [
    "p1_openai_4judges.json",
    "p2_deepseek_4judges.json",
    "p3_gemini_4judges.json",
    "p4_xai_4judges.json"
  ],
  "scenarios": [
    "cisco_uc1.json",
    "cisco_uc2.json",
    "cisco_uc3.json",
    "huawei_uc1.json",
    "huawei_uc2.json",
    "huawei_uc3.json"
  ]
}
EOF

cat > "$BASE/scripts/run_matrix_api.py" <<'EOF'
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
from typing import Any, Dict, Tuple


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


def post_json(api_url: str, payload: Dict[str, Any], timeout_seconds: int) -> Tuple[int, Dict[str, Any], str]:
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
            return resp.getcode(), json.loads(raw_body), raw_body
    except urllib.error.HTTPError as e:
        raw_body = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw_body)
        except json.JSONDecodeError:
            parsed = {"raw_body": raw_body}
        return e.code, parsed, raw_body


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Executa a matriz do experimento via API /v1/translate.")
    parser.add_argument("--manifest", required=True, help="Caminho para o manifesto JSON.")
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
        req_start = time.perf_counter()

        metadata = {
            "scenario": scenario_name,
            "profile": profile_name,
            "repetition": repetition,
            "api_url": api_url,
            "started_at": started_at,
            "timeout_seconds": timeout_seconds,
        }

        try:
            http_status, response_json, raw_body = post_json(api_url, payload, timeout_seconds)
            req_elapsed = time.perf_counter() - req_start
            total_elapsed = time.perf_counter() - overall_start

            metadata.update({
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "duration_seconds": round(req_elapsed, 3),
                "http_status": http_status,
            })

            dump_json(run_dir / "response.json", response_json)
            (run_dir / "response.raw.json").write_text(raw_body, encoding="utf-8")

            brief = extract_brief(response_json)
            if 200 <= http_status < 300:
                success += 1
                status_label = "DONE "
            else:
                failure += 1
                status_label = "FAIL "

            print(
                f"[{index:02d}/{total:02d}] {status_label}scenario={scenario_name} profile={profile_name} "
                f"repetition={repetition} http={http_status} {brief} "
                f"elapsed_request={req_elapsed:.1f}s elapsed_total={total_elapsed:.1f}s"
            )
        except Exception as exc:  # noqa: BLE001
            req_elapsed = time.perf_counter() - req_start
            total_elapsed = time.perf_counter() - overall_start
            failure += 1

            metadata.update({
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "duration_seconds": round(req_elapsed, 3),
                "http_status": None,
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
            })

            dump_json(run_dir / "response.json", {"error": {"type": type(exc).__name__, "message": str(exc)}})
            print(
                f"[{index:02d}/{total:02d}] ERROR scenario={scenario_name} profile={profile_name} "
                f"repetition={repetition} exception={type(exc).__name__}: {exc} "
                f"elapsed_request={req_elapsed:.1f}s elapsed_total={total_elapsed:.1f}s"
            )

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
EOF

cat > "$BASE/scripts/aggregate_results.py" <<'EOF'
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
EOF

cat > "$BASE/scripts/build_tables.py" <<'EOF'
#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Dict, List


PROFILE_LABELS = {
    "p1_openai_4judges": "P1 (OpenAI)",
    "p2_deepseek_4judges": "P2 (DeepSeek)",
    "p3_gemini_4judges": "P3 (Gemini)",
    "p4_xai_4judges": "P4 (XAI)",
}

SCENARIO_LABELS = {
    "cisco_uc1": "UC1 -- Cisco",
    "cisco_uc2": "UC2 -- Cisco",
    "cisco_uc3": "UC3 -- Cisco",
    "huawei_uc1": "UC1 -- Huawei",
    "huawei_uc2": "UC2 -- Huawei",
    "huawei_uc3": "UC3 -- Huawei",
}

PROFILE_ORDER = [
    "p1_openai_4judges",
    "p2_deepseek_4judges",
    "p3_gemini_4judges",
    "p4_xai_4judges",
]

SCENARIO_ORDER = [
    "cisco_uc1",
    "cisco_uc2",
    "cisco_uc3",
    "huawei_uc1",
    "huawei_uc2",
    "huawei_uc3",
]


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: List[Dict[str, str]], fieldnames: List[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def latex_escape(value: str) -> str:
    replacements = {
        "\\": "\\textbackslash{}",
        "_": "\\_",
        "&": "\\&",
        "%": "\\%",
        "$": "\\$",
        "#": "\\#",
        "{": "\\{",
        "}": "\\}",
    }
    out = value
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera tabelas CSV e LaTeX a partir dos CSVs agregados.")
    parser.add_argument("--aggregated-dir", required=True, help="Diretório com os CSVs agregados.")
    parser.add_argument("--out-dir", required=True, help="Diretório de saída para as tabelas.")
    return parser.parse_args()


def build_functional_table(aggregated_dir: Path, out_dir: Path) -> None:
    rows = read_csv(aggregated_dir / "scenario_profile_summary.csv")
    matrix: Dict[str, Dict[str, str]] = {}
    for row in rows:
        matrix.setdefault(row["scenario"], {})[row["profile"]] = row["display_cell"]

    out_rows: List[Dict[str, str]] = []
    for scenario in SCENARIO_ORDER:
        out_row = {"scenario": SCENARIO_LABELS.get(scenario, scenario)}
        for profile in PROFILE_ORDER:
            out_row[PROFILE_LABELS[profile]] = matrix.get(scenario, {}).get(profile, "--")
        out_rows.append(out_row)

    fieldnames = ["scenario"] + [PROFILE_LABELS[p] for p in PROFILE_ORDER]
    write_csv(out_dir / "functional_results.csv", out_rows, fieldnames)

    tex_lines = [
        "\\begin{table*}[ht]",
        "\\centering",
        "\\caption{Resultados funcionais por cenário e perfil de pipeline. Cada célula indica votos favoráveis/4 e, entre parênteses, o veredito agregado final (C = correct, I = incorrect).}",
        "\\label{tab:functional-results}",
        "\\begin{tabular}{lcccc}",
        "\\hline",
        " \\textbf{Cenário} & \\textbf{P1 (OpenAI)} & \\textbf{P2 (DeepSeek)} & \\textbf{P3 (Gemini)} & \\textbf{P4 (XAI)} \\\\",
        "\\hline",
    ]
    for row in out_rows:
        tex_lines.append(
            f" {latex_escape(row['scenario'])} & {latex_escape(row['P1 (OpenAI)'])} & {latex_escape(row['P2 (DeepSeek)'])} & {latex_escape(row['P3 (Gemini)'])} & {latex_escape(row['P4 (XAI)'])} \\\\"
        )
    tex_lines += [
        "\\hline",
        "\\end{tabular}",
        "\\end{table*}",
        "",
    ]
    (out_dir / "functional_results.tex").write_text("\n".join(tex_lines), encoding="utf-8")


def build_telemetry_table(aggregated_dir: Path, out_dir: Path) -> None:
    rows = read_csv(aggregated_dir / "profile_telemetry_summary.csv")

    out_rows: List[Dict[str, str]] = []
    by_profile = {row["profile"]: row for row in rows}
    for profile in PROFILE_ORDER:
        row = by_profile.get(profile, {})
        out_rows.append({
            "profile": PROFILE_LABELS.get(profile, profile),
            "cases_correct_label": row.get("cases_correct_label", "--/6"),
            "mean_correct_votes": row.get("mean_correct_votes", "--"),
            "mean_total_latency_s": row.get("mean_total_latency_s", "--"),
            "mean_total_tokens": row.get("mean_total_tokens", "--"),
            "mean_total_tps": row.get("mean_total_tps", "--"),
        })

    fieldnames = [
        "profile",
        "cases_correct_label",
        "mean_correct_votes",
        "mean_total_latency_s",
        "mean_total_tokens",
        "mean_total_tps",
    ]
    write_csv(out_dir / "telemetry_results.csv", out_rows, fieldnames)

    tex_lines = [
        "\\begin{table*}[ht]",
        "\\centering",
        "\\caption{Telemetria agregada por perfil de pipeline. Casos corretos indica o número de cenários cujo veredito final foi correct.}",
        "\\label{tab:telemetry-results}",
        "\\begin{tabular}{lccccc}",
        "\\hline",
        " \\textbf{Perfil} & \\textbf{Casos corretos} & \\textbf{Média de votos} & \\textbf{Latência média (s)} & \\textbf{Tokens médios} & \\textbf{Tokens/s médios} \\\\",
        "\\hline",
    ]
    for row in out_rows:
        tex_lines.append(
            f" {latex_escape(row['profile'])} & {latex_escape(row['cases_correct_label'])} & {latex_escape(row['mean_correct_votes'])} & {latex_escape(row['mean_total_latency_s'])} & {latex_escape(row['mean_total_tokens'])} & {latex_escape(row['mean_total_tps'])} \\\\"
        )
    tex_lines += [
        "\\hline",
        "\\end{tabular}",
        "\\end{table*}",
        "",
    ]
    (out_dir / "telemetry_results.tex").write_text("\n".join(tex_lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    aggregated_dir = Path(args.aggregated_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    build_functional_table(aggregated_dir, out_dir)
    build_telemetry_table(aggregated_dir, out_dir)

    print(f"OK: gerado {out_dir / 'functional_results.csv'}")
    print(f"OK: gerado {out_dir / 'functional_results.tex'}")
    print(f"OK: gerado {out_dir / 'telemetry_results.csv'}")
    print(f"OK: gerado {out_dir / 'telemetry_results.tex'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
EOF

chmod +x \
  "$BASE/scripts/run_matrix_api.py" \
  "$BASE/scripts/aggregate_results.py" \
  "$BASE/scripts/build_tables.py"

echo
echo "Estrutura criada em: $BASE"
echo "Próximo passo:"
echo "  1) docker compose up --build"
echo "  2) python3 $BASE/scripts/run_matrix_api.py --manifest $BASE/manifests/matrix.json"
echo "  3) python3 $BASE/scripts/aggregate_results.py --raw-dir $BASE/outputs/raw --out-dir $BASE/outputs/aggregated"
echo "  4) python3 $BASE/scripts/build_tables.py --aggregated-dir $BASE/outputs/aggregated --out-dir $BASE/outputs/tables"
