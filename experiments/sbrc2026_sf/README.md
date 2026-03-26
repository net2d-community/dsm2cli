# SBRC 2026 – Experimento do Salão de Ferramentas

Estrutura para executar, consolidar e publicar os artefatos do experimento do artigo do **dsm2cli** usando a API `/v1/translate`.

## Objetivo

Este diretório contém os insumos, scripts e resultados do experimento usado na seção de **Resultados e Discussão** do artigo do SBRC 2026 – Salão de Ferramentas.

A proposta do experimento é comparar diferentes **perfis de pipeline** para tradução de DSM para CLI, mantendo um mesmo contrato de entrada e saída e coletando:

- status da tradução;
- votos individuais dos juízes;
- veredito agregado;
- telemetria de latência e tokens.

## Estrutura

- `profiles/`: perfis P1..P4 (**1 tradutor + 3 juízes**, sem autojulgamento)
- `scenarios/`: seis cenários (UC1..UC3 × Cisco/Huawei)
- `manifests/`: matriz declarativa do experimento
- `scripts/`: execução da matriz e consolidação dos resultados
- `outputs/raw/`: requests/responses brutos por execução
- `outputs/aggregated/`: resultados consolidados e tabelas
- `archive/`: snapshots intermediários ou rodadas antigas
- `paper_artifacts/`: snapshot estável dos artefatos usados no artigo

## Perfis de pipeline

Os perfis atualmente configurados são:

- `P1`: tradutor **OpenAI**; juízes **DeepSeek, Gemini e XAI**
- `P2`: tradutor **DeepSeek**; juízes **OpenAI, Gemini e XAI**
- `P3`: tradutor **Gemini**; juízes **OpenAI, DeepSeek e XAI**
- `P4`: tradutor **XAI**; juízes **OpenAI, DeepSeek e Gemini**

Essa configuração evita **autojulgamento**, isto é, o tradutor nunca aparece como juiz do próprio pipeline.

## Cenários

A matriz atual utiliza seis cenários reprodutíveis:

- `cisco_uc1.json`
- `cisco_uc2.json`
- `cisco_uc3.json`
- `huawei_uc1.json`
- `huawei_uc2.json`
- `huawei_uc3.json`

Eles representam três casos de uso iniciais:

- **UC1**: porta L2 em modo access
- **UC2**: porta L2 em modo tagged com VLAN não-tagged
- **UC3**: interface L3 com endereçamento IPv4

## Arquivo de configuração da matriz

O experimento é controlado por:

`experiments/sbrc2026_sf/manifests/matrix.json`

Exemplo de estrutura:

~~~json
{
  "api_url": "http://localhost:8000/v1/translate",
  "timeout_seconds": 900,
  "repetitions": 3,
  "profiles": [
    "p1_openai_3judges.json",
    "p2_deepseek_3judges.json",
    "p3_gemini_3judges.json",
    "p4_xai_3judges.json"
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
~~~

## Como mudar o número de repetições

Edite o campo `repetitions` em:

`experiments/sbrc2026_sf/manifests/matrix.json`

Por exemplo:

~~~json
"repetitions": 1
~~~

para uma rodada simples, ou:

~~~json
"repetitions": 3
~~~

para três repetições por combinação de cenário e perfil.

## Como mudar as configurações do teste

### Alterar perfis usados
Edite a lista `profiles` em `matrix.json`.

### Alterar cenários usados
Edite a lista `scenarios` em `matrix.json`.

### Alterar URL da API
Edite o campo `api_url` em `matrix.json`.

### Alterar timeout por requisição
Edite o campo `timeout_seconds` em `matrix.json`.

## Uso

### 1. Subir a API

Na raiz do projeto:

~~~bash
docker compose up --build
~~~

### 2. Executar a matriz

~~~bash
python3 experiments/sbrc2026_sf/scripts/run_matrix_api.py \
  --manifest experiments/sbrc2026_sf/manifests/matrix.json \
  --sleep-between 5 \
  --max-attempts 3 \
  --retry-backoff 15
~~~

### Parâmetros principais do runner

- `--sleep-between`: pausa, em segundos, entre execuções
- `--max-attempts`: número máximo de tentativas por execução
- `--retry-backoff`: espera base, em segundos, entre tentativas

Essas opções ajudam a reduzir problemas com limites temporários de provedores LLM.

## Como limpar os outputs

### Limpar somente os resultados brutos e consolidados da rodada atual

~~~bash
rm -rf experiments/sbrc2026_sf/outputs/raw/*
rm -rf experiments/sbrc2026_sf/outputs/aggregated/*
~~~

### Limpar também tabelas finais, se estiver usando `outputs/tables/`

~~~bash
rm -rf experiments/sbrc2026_sf/outputs/tables/*
~~~

## Fluxo recomendado para uma nova rodada

### 1. Guardar a rodada anterior, se necessário

~~~bash
mkdir -p experiments/sbrc2026_sf/archive
cp -r experiments/sbrc2026_sf/outputs \
      experiments/sbrc2026_sf/archive/outputs_backup_$(date +%Y%m%d_%H%M%S)
~~~

### 2. Limpar outputs

~~~bash
rm -rf experiments/sbrc2026_sf/outputs/raw/*
rm -rf experiments/sbrc2026_sf/outputs/aggregated/*
~~~

### 3. Ajustar `matrix.json`
- mudar `repetitions`
- ajustar `profiles`
- ajustar `scenarios`
- ajustar `timeout_seconds`, se necessário

### 4. Rodar a matriz

~~~bash
python3 experiments/sbrc2026_sf/scripts/run_matrix_api.py \
  --manifest experiments/sbrc2026_sf/manifests/matrix.json \
  --sleep-between 5 \
  --max-attempts 3 \
  --retry-backoff 15
~~~

### 5. Consolidar os resultados

~~~bash
python3 experiments/sbrc2026_sf/scripts/summarize_dsm2cli_experiment.py \
  --raw-dir experiments/sbrc2026_sf/outputs/raw \
  --out-dir experiments/sbrc2026_sf/outputs/aggregated
~~~

## Arquivos gerados na consolidação

Após a consolidação, são gerados arquivos como:

- `run_summary.csv`
- `functional_results.csv`
- `functional_results.tex`
- `telemetry_results.csv`
- `telemetry_results.tex`
- `summarize_info.txt`

por padrão em:

`experiments/sbrc2026_sf/outputs/aggregated/`

## Como interpretar os resultados

### `run_summary.csv`
Uma linha por execução individual.

### `functional_results.csv`
Resumo funcional por cenário e perfil.

### `functional_results.tex`
Tabela em LaTeX pronta para o artigo.

### `telemetry_results.csv`
Resumo agregado de latência, votos e tokens por perfil.

### `telemetry_results.tex`
Tabela em LaTeX pronta para o artigo.

### `summarize_info.txt`
Informações auxiliares sobre a consolidação, como:
- número de diretórios detectados;
- execuções completas;
- execuções mantidas após deduplicação;
- diretórios ignorados, se houver.

## Snapshot dos artefatos do artigo

Os artefatos do experimento reportado no artigo podem ser congelados em:

`experiments/sbrc2026_sf/paper_artifacts/`

Esse snapshot pode incluir:

- `scenarios/`
- `profiles/`
- `manifests/`
- `scripts/`
- `prompts/`
- `results/aggregated/`
- `results/raw/`

A ideia é manter uma cópia estável dos artefatos usados no paper, separada da área viva de trabalho em `outputs/`.

## Observações práticas

- O experimento usa a **API** como caminho principal, exercitando o serviço de forma próxima ao uso real.
- O `run_matrix_api.py` imprime o progresso no console, incluindo cenário, perfil, repetição, tentativas e tempo decorrido.
- O runner possui proteções para execuções longas:
  - pausa entre requisições;
  - múltiplas tentativas;
  - backoff entre tentativas.
- O script de consolidação foi ajustado para:
  - ignorar diretórios incompletos;
  - deduplicar execuções repetidas da mesma combinação;
  - gerar tabelas em CSV e LaTeX.
- Para submissão e reprodutibilidade do artigo, recomenda-se versionar `paper_artifacts/` e os resultados consolidados, e manter `outputs/raw/` como área de trabalho temporária.

## Fluxo resumido

1. Subir a API com `docker compose up --build`
2. Ajustar `matrix.json`
3. Limpar os outputs
4. Rodar a matriz com `run_matrix_api.py`
5. Consolidar com `summarize_dsm2cli_experiment.py`
6. Usar os arquivos em `outputs/aggregated/` no artigo
7. Congelar os artefatos finais em `paper_artifacts/`