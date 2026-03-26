#!/usr/bin/env python3
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
from statistics import mean

PROFILE_ORDER = ['p1_openai_4judges','p2_deepseek_4judges','p3_gemini_4judges','p4_xai_4judges']
SCENARIO_ORDER = ['cisco_uc1','cisco_uc2','cisco_uc3','huawei_uc1','huawei_uc2','huawei_uc3']
SCENARIO_LABEL = {
    'cisco_uc1':'UC1 -- Cisco','cisco_uc2':'UC2 -- Cisco','cisco_uc3':'UC3 -- Cisco',
    'huawei_uc1':'UC1 -- Huawei','huawei_uc2':'UC2 -- Huawei','huawei_uc3':'UC3 -- Huawei',
}
PROFILE_LABEL = {
    'p1_openai_4judges':'P1 (OpenAI)','p2_deepseek_4judges':'P2 (DeepSeek)',
    'p3_gemini_4judges':'P3 (Gemini)','p4_xai_4judges':'P4 (XAI)',
}

def load_json(path: Path):
    with path.open('r', encoding='utf-8') as f:
        return json.load(f)

def collect_rows(raw_dir: Path):
    rows = []
    for run_dir in sorted([p for p in raw_dir.iterdir() if p.is_dir()]):
        meta = load_json(run_dir / 'metadata.json')
        resp = load_json(run_dir / 'response.json')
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
        if correct is None:
            final = 'unknown'
        else:
            final = 'correct' if correct >= threshold else 'incorrect'
        rows.append({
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
    return sorted(rows, key=lambda r: (SCENARIO_ORDER.index(r['scenario']), PROFILE_ORDER.index(r['profile']), r['repetition']))

def write_csv(path: Path, fieldnames, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader(); w.writerows(rows)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw-dir', required=True)
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    raw_dir = Path(args.raw_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = collect_rows(raw_dir)
    if not rows:
        raise SystemExit('Nenhuma execução encontrada em outputs/raw')
    write_csv(out_dir / 'run_summary.csv', list(rows[0].keys()), rows)

    func_rows = []
    for scen in SCENARIO_ORDER:
        entry = {'Cenário': SCENARIO_LABEL[scen]}
        for prof in PROFILE_ORDER:
            matches = [r for r in rows if r['scenario'] == scen and r['profile'] == prof]
            if not matches:
                entry[PROFILE_LABEL[prof]] = '--'
                continue
            if len(matches) == 1:
                r = matches[0]
                if r['translation_status'] != 'ok':
                    entry[PROFILE_LABEL[prof]] = 'U'
                else:
                    entry[PROFILE_LABEL[prof]] = f"{r['correct_votes']}/{r['judge_count']} ({'C' if r['final_verdict']=='correct' else 'I'})"
            else:
                judged = [r for r in matches if r['translation_status'] == 'ok' and r['correct_votes'] is not None]
                if not judged:
                    entry[PROFILE_LABEL[prof]] = 'U'
                else:
                    avg_votes = mean(r['correct_votes'] for r in judged)
                    avg_judges = judged[0]['judge_count']
                    correct_runs = sum(1 for r in matches if r['final_verdict'] == 'correct')
                    entry[PROFILE_LABEL[prof]] = f"{avg_votes:.2f}/{avg_judges} [{correct_runs}/{len(matches)} C]"
        func_rows.append(entry)
    write_csv(out_dir / 'functional_results.csv', list(func_rows[0].keys()), func_rows)

    tele_rows = []
    for prof in PROFILE_ORDER:
        prof_rows = [r for r in rows if r['profile'] == prof]
        judged = [r for r in prof_rows if r['translation_status'] == 'ok' and r['correct_votes'] is not None]
        tele_rows.append({
            'Perfil': PROFILE_LABEL[prof],
            'Casos corretos': f"{sum(1 for r in prof_rows if r['final_verdict'] == 'correct')}/{len(prof_rows)}",
            'Casos julgados': f"{sum(1 for r in prof_rows if r['translation_status'] == 'ok')}/{len(prof_rows)}",
            'Média de votos': f"{mean([r['correct_votes'] for r in judged]):.3f}" if judged else '',
            'Latência média (s)': f"{mean([r['duration_seconds'] for r in prof_rows if r['duration_seconds'] is not None]):.3f}",
            'Tokens médios tradutor': f"{mean([r['translator_tokens'] for r in prof_rows if r['translator_tokens'] is not None]):.1f}",
            'Tokens médios totais': f"{mean([r['total_tokens'] for r in judged if r['total_tokens'] is not None]):.1f}" if judged else '',
            'Tokens/s médios total': f"{mean([r['total_tps'] for r in judged if r['total_tps'] is not None]):.3f}" if judged else '',
        })
    write_csv(out_dir / 'telemetry_results.csv', list(tele_rows[0].keys()), tele_rows)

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
        func_tex.append(f"{row['Cenário']} & {row['P1 (OpenAI)']} & {row['P2 (DeepSeek)']} & {row['P3 (Gemini)']} & {row['P4 (XAI)']} \\")
    func_tex += [r'\hline', r'\end{tabular}', r'\end{table*}', '']
    (out_dir / 'functional_results.tex').write_text('\n'.join(func_tex), encoding='utf-8')

    tele_tex = [
        r'\begin{table*}[ht]',
        r'\centering',
        r'\caption{Telemetria agregada por perfil de pipeline.}',
        r'\label{tab:telemetry-results}',
        r'\begin{tabular}{lcccccc}',
        r'\hline',
        r'\textbf{Perfil} & \textbf{Casos corretos} & \textbf{Casos julgados} & \textbf{Média de votos} & \textbf{Latência média (s)} & \textbf{Tokens médios tradutor} & \textbf{Tokens/s médios total} \\',
        r'\hline',
    ]
    for row in tele_rows:
        tele_tex.append(f"{row['Perfil']} & {row['Casos corretos']} & {row['Casos julgados']} & {row['Média de votos']} & {row['Latência média (s)']} & {row['Tokens médios tradutor']} & {row['Tokens/s médios total']} \\")
    tele_tex += [r'\hline', r'\end{tabular}', r'\end{table*}', '']
    (out_dir / 'telemetry_results.tex').write_text('\n'.join(tele_tex), encoding='utf-8')
    print(f'Arquivos gerados em: {out_dir}')

if __name__ == '__main__':
    main()
