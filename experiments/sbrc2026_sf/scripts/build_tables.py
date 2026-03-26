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
