# SBRC 2026 – Experimento do Salão de Ferramentas

Estrutura para executar, agregar e gerar tabelas do experimento do artigo do **dsm2cli** usando a API `/v1/translate`.

## Objetivo

Este diretório contém os artefatos do experimento usado na seção de **Resultados e Discussão** do artigo do SBRC 2026 – Salão de Ferramentas.

A proposta do experimento é comparar diferentes **perfis de pipeline** para tradução DSM→CLI, mantendo um mesmo contrato de entrada e saída e coletando:

- status da tradução;
- votos individuais dos juízes;
- veredito agregado;
- telemetria de latência e tokens.

## Estrutura

- `profiles/`: perfis P1..P4 (**1 tradutor + 3 juízes**, sem autojulgamento)
- `scenarios/`: seis cenários (UC1..UC3 × Cisco/Huawei)
- `manifests/`: matriz declarativa do experimento
- `scripts/`: execução da matriz e sumarização dos resultados
- `outputs/raw/`: requests/responses brutos por execução
- `outputs/aggregated/`: CSVs agregados e tabelas geradas
- `outputs/tables/`: diretório opcional para cópias finais das tabelas em CSV/LaTeX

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
- **UC2**: porta L2 em modo trunk com VLAN nativa
- **UC3**: interface L3 com endereçamento IPv4

## Uso

### 1. Subir a API

Na raiz do projeto:

~~~bash
docker compose up --build
~~~

### 2. Executar uma rodada completa da matriz

~~~bash
python3 experiments/sbrc2026_sf/scripts/run_matrix_api.py \
  --manifest experiments/sbrc2026_sf/manifests/matrix.json \
  --sleep-between 5 \
  --max-attempts 3 \
  --retry-backoff 15
~~~

### 3. Sumarizar os resultados e gerar tabelas

~~~bash
python3 experiments/sbrc2026_sf/scripts/summarize_dsm2cli_experiment.py \
  --raw-dir experiments/sbrc2026_sf/outputs/raw \
  --out-dir experiments/sbrc2026_sf/outputs/aggregated
~~~

## Saídas geradas

Após a execução da matriz, os artefatos brutos ficam em:

`experiments/sbrc2026_sf/outputs/raw/`

Cada execução gera uma pasta contendo, em geral:

- `request.json`
- `response.json`
- `metadata.json`

Após a sumarização, são gerados arquivos como:

- `run_summary.csv`
- `functional_results.csv`
- `functional_results.tex`
- `telemetry_results.csv`
- `telemetry_results.tex`

por padrão em:

`experiments/sbrc2026_sf/outputs/aggregated/`

## Repetições

O manifesto nasce com:

~~~json
"repetitions": 1
~~~

para validar a matriz completa em uma primeira rodada.

Depois dessa validação inicial, recomenda-se alterar para:

~~~json
"repetitions": 3
~~~

em:

`experiments/sbrc2026_sf/manifests/matrix.json`

Isso permite obter resultados mais robustos para a seção de resultados, especialmente para métricas de telemetria como latência e tokens.

## Observações práticas

- O experimento usa a **API** como caminho principal, exercitando o serviço de forma próxima ao uso real.
- O `run_matrix_api.py` imprime o progresso no console, incluindo cenário, perfil, repetição, tempo decorrido e status da execução.
- O runner possui proteções para execuções longas:
  - pausa entre requisições (`--sleep-between`);
  - múltiplas tentativas (`--max-attempts`);
  - backoff entre novas tentativas (`--retry-backoff`).
- Em caso de limitações temporárias de provedores LLM, recomenda-se revisar os logs e, se necessário, repetir apenas a rodada afetada.
- Para o artigo, a primeira rodada pode ser usada como validação inicial da matriz; a versão final da seção de resultados deve preferencialmente usar `repetitions = 3`.

## Fluxo recomendado

1. Subir a API com `docker compose up --build`
2. Rodar a matriz completa com `run_matrix_api.py`
3. Sumarizar os resultados com `summarize_dsm2cli_experiment.py`
4. Usar os arquivos `.csv` e `.tex` gerados em `outputs/aggregated/` na seção de resultados do artigo