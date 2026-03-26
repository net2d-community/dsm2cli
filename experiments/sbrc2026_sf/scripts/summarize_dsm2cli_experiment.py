#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from statistics import mean

PROFILE_ORDER = [
    'p1_openai_3judges',
    'p2_deepseek_3judges',
    'p3_gemini_3judges',
    'p4_xai_3judges',
]

SCENARIO_ORDER = [
    'cisco_uc1',
    'cisco_uc2',
    'cisco_uc3',
    'huawei_uc1',
    'huawei_uc2',
    'huawei_uc3',
]

SCENARIO_LABEL = {
    'cisco_uc1': 'UC1 -- Cisco',
    'cisco_uc2': 'UC2 -- Cisco',
    'cisco_uc3': 'UC3 -- Cisco',
    'huawei_uc1': 'UC1 -- Huawei',
    'huawei_uc2': 'UC2 -- Huawei',
    'huawei_uc3': 'UC3 -- Huawei',
}

PROFILE_LABEL = {
    'p1_openai_3judges': 'P1 (OpenAI)',
    'p2_deepseek_3judges': 'P2 (DeepSeek)',
    'p3_gemini_3judges': 'P3 (Gemini)',
    'p4_xai_3judges': 'P4 (XAI)',
}


def load_json(path: Path):
    with path.open('r', encoding='utf-8') as f:
        return json.load(f)


def safe_mean(values):
    vals = [v for v in values if v is not None]
    return mean(vals) if vals else None


def row_sort_key(row):
    scen_idx = SCENARIO_ORDER.index(row['scenario']) if row['scenario'] in SCENARIO_ORDER else 999
    prof_idx = PROFILE_ORDER.index(row['profile']) if row['profile'] in PROFILE_ORDER else 999
    return (scen_idx, prof_idx, row['repetition'])


def collect_rows(raw_dir: Path):
    rows = []
    skipped = []

    for run_dir in sorted([p for p in raw_dir.iterdir() if p.is_dir()]):
        meta_path = run_dir / 'metadata.json'
        resp_path = run_dir / 'response.json'

        if not meta_path.exists() or not resp_path.exists():
            skipped.append(run_dir.name)
            continue

        meta = load_json(meta_path)
        resp = load_json(resp_path)

        trans = resp.get('translation') or {}
        status = trans.get('status')
        summary = resp.get('summary') or {}
        policy = resp.get('policy') or {}
        timing = resp.get('timing_ms') or {}
        tokens = resp.get('tokens_usage') or {}
        tps = resp.get('tokens_per_sec') or {}

        correct = ((summary.get('correct') or {}).get('count'))
        incorrect = ((summary.get('incorrect') or {}).get('count'))
        judge_count = policy.get('judge_count') or 0
        threshold = policy.get('majority_threshold') or ((judge_count // 2) + 1 if judge_count else None)

        if correct is None or threshold is None:
            final = 'unknown'
        else:
            final = 'correct' if correct >= threshold else 'incorrect'

        rows.append({
            'run_dir': run_dir.name,
            'scenario': meta['scenario'],
            'profile': meta['profile'],
            'repetition': meta['repetition'],
            'http_status': meta.get('http_status'),
            'translation_status': status,
            'correct_votes': correct,
            'incorrect_votes': incorrect,
            'judge_count': judge_count,
            'final_verdict': final,
            'duration_seconds': meta.get('duration_seconds'),
            'translator_ms': timing.get('translator'),
            'total_judging_ms': timing.get('total_judging'),
            'translator_tokens': ((tokens.get('translator') or {}).get('total_tokens')),
            'total_tokens': ((tokens.get('total') or {}).get('total_tokens')),
            'translator_tps': tps.get('translator'),
            'total_tps': tps.get('total'),
        })

    # deduplicação: mantém a execução mais recente por (scenario, profile, repetition)
    dedup = {}
    for row in rows:
        key = (row['scenario'], row['profile'], row['repetition'])
        prev = dedup.get(key)
        if prev is None or row['run_dir'] > prev['run_dir']:
            dedup[key] = row

    final_rows = sorted(dedup.values(), key=row_sort_key)
    return final_rows, skipped, rows


def write_csv(path: Path, fieldnames, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw-dir', required=True)
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()

    raw_dir = Path(args.raw_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows, skipped, all_complete_rows = collect_rows(raw_dir)

    if not rows:
        raise SystemExit('Nenhuma execução válida encontrada em outputs/raw')

    # CSV base
    base_rows = [{k: v for k, v in r.items() if k != 'run_dir'} for r in rows]
    write_csv(out_dir / 'run_summary.csv', list(base_rows[0].keys()), base_rows)

    # Log auxiliar
    info_lines = []
    info_lines.append(f"raw_dirs_detected={len([p for p in raw_dir.iterdir() if p.is_dir()])}")
    info_lines.append(f"complete_runs_detected={len(all_complete_rows)}")
    info_lines.append(f"deduped_runs_kept={len(rows)}")
    if skipped:
        info_lines.append("skipped_incomplete_dirs:")
        for name in skipped:
            info_lines.append(f"- {name}")
    (out_dir / 'summarize_info.txt').write_text('\n'.join(info_lines) + '\n', encoding='utf-8')

    # Tabela funcional
    func_rows = []
    for scen in SCENARIO_ORDER:
        entry = {'Cenário': SCENARIO_LABEL[scen]}
        for prof in PROFILE_ORDER:
            matches = [r for r in rows if r['scenario'] == scen and r['profile'] == prof]
            if not matches:
                entry[PROFILE_LABEL[prof]] = '--'
                continue

            r = matches[0]
            if r['translation_status'] != 'ok':
                entry[PROFILE_LABEL[prof]] = 'U'
            else:
                verdict_letter = 'C' if r['final_verdict'] == 'correct' else 'I'
                entry[PROFILE_LABEL[prof]] = f"{r['correct_votes']}/{r['judge_count']} ({verdict_letter})"

        func_rows.append(entry)

    write_csv(out_dir / 'functional_results.csv', list(func_rows[0].keys()), func_rows)

    # Tabela de telemetria
    tele_rows = []
    for prof in PROFILE_ORDER:
        prof_rows = [r for r in rows if r['profile'] == prof]
        judged = [r for r in prof_rows if r['translation_status'] == 'ok' and r['correct_votes'] is not None]

        lat_mean = safe_mean([r['duration_seconds'] for r in prof_rows])
        tr_tok_mean = safe_mean([r['translator_tokens'] for r in prof_rows])
        total_tok_mean = safe_mean([r['total_tokens'] for r in judged])
        votes_mean = safe_mean([r['correct_votes'] for r in judged])
        tps_mean = safe_mean([r['total_tps'] for r in judged])

        tele_rows.append({
            'Perfil': PROFILE_LABEL[prof],
            'Casos corretos': f"{sum(1 for r in prof_rows if r['final_verdict'] == 'correct')}/{len(prof_rows)}" if prof_rows else '0/0',
            'Casos julgados': f"{sum(1 for r in prof_rows if r['translation_status'] == 'ok')}/{len(prof_rows)}" if prof_rows else '0/0',
            'Média de votos': f"{votes_mean:.3f}" if votes_mean is not None else '',
            'Latência média (s)': f"{lat_mean:.3f}" if lat_mean is not None else '',
            'Tokens médios tradutor': f"{tr_tok_mean:.1f}" if tr_tok_mean is not None else '',
            'Tokens médios totais': f"{total_tok_mean:.1f}" if total_tok_mean is not None else '',
            'Tokens/s médios total': f"{tps_mean:.3f}" if tps_mean is not None else '',
        })

    write_csv(out_dir / 'telemetry_results.csv', list(tele_rows[0].keys()), tele_rows)

    # LaTeX funcional
    func_tex = [
        r'\begin{table*}[ht]',
        r'\centering',
        r'\caption{Resultados funcionais por cenário e perfil de pipeline. U = tradução com status \textit{unsupported}, sem votos dos juízes.}',
        r'\label{tab:functional-results}',
        r'\begin{tabular}{lcccc}',
        r'\hline',
        r'\textbf{Cenário} & \textbf{P1 (OpenAI)} & \textbf{P2 (DeepSeek)} & \textbf{P3 (Gemini)} & \textbf{P4 (XAI)} \\',
        r'\hline',
    ]
    for row in func_rows:
        func_tex.append(
            f"{row['Cenário']} & {row['P1 (OpenAI)']} & {row['P2 (DeepSeek)']} & {row['P3 (Gemini)']} & {row['P4 (XAI)']} \\\\"
        )
    func_tex += [r'\hline', r'\end{tabular}', r'\end{table*}', '']
    (out_dir / 'functional_results.tex').write_text('\n'.join(func_tex), encoding='utf-8')

    # LaTeX telemetria
    tele_tex = [
        r'\begin{table*}[ht]',
        r'\centering',
        r'\caption{Telemetria agregada por perfil de pipeline.}',
        r'\label{tab:telemetry-results}',
        r'\begin{tabular}{lccccccc}',
        r'\hline',
        r'\textbf{Perfil} & \textbf{Casos corretos} & \textbf{Casos julgados} & \textbf{Média de votos} & \textbf{Latência média (s)} & \textbf{Tokens médios tradutor} & \textbf{Tokens médios totais} & \textbf{Tokens/s médios total} \\',
        r'\hline',
    ]
    for row in tele_rows:
        tele_tex.append(
            f"{row['Perfil']} & {row['Casos corretos']} & {row['Casos julgados']} & {row['Média de votos']} & {row['Latência média (s)']} & {row['Tokens médios tradutor']} & {row['Tokens médios totais']} & {row['Tokens/s médios total']} \\\\"
        )
    tele_tex += [r'\hline', r'\end{tabular}', r'\end{table*}', '']
    (out_dir / 'telemetry_results.tex').write_text('\n'.join(tele_tex), encoding='utf-8')

    print(f'Arquivos gerados em: {out_dir}')
    if skipped:
        print('Diretórios incompletos ignorados:')
        for name in skipped:
            print(f'  - {name}')


if __name__ == '__main__':
    main()
