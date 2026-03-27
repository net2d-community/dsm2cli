# SBRC 2026 – Experimento do Salão de Ferramentas

Este diretório reúne os insumos, scripts e artefatos usados para executar, consolidar e documentar o experimento apresentado no artigo do **dsm2cli** submetido ao **Salão de Ferramentas do SBRC 2026**.

> Este README é **complementar** ao README principal do repositório.  
> Use o `README.md` da raiz para instalação da ferramenta, configuração do ambiente e subida da API/UI com Docker Compose.  
> Use este documento para **reproduzir a rodada experimental do artigo**.

---

## Objetivo

O experimento avalia diferentes **perfis de pipeline** para tradução de intenções estruturadas (DSM) em CLI, mantendo um mesmo contrato de entrada e saída e coletando, para cada execução:

- status da tradução;
- CLI gerada;
- votos individuais dos juízes;
- veredito agregado;
- telemetria, como latência e uso de tokens.

A execução é feita por meio da **API `/v1/translate`**, exercitando a ferramenta de forma próxima ao seu uso real.

---

## Visão geral da matriz experimental

A configuração padrão deste diretório utiliza:

- **4 perfis de pipeline**
- **6 cenários**
- **3 repetições por combinação**

Isso resulta em:

- **72 execuções totais** (`4 × 6 × 3`)

Como cada execução usa:

- **1 tradutor**
- **3 juízes**

a rodada padrão aciona, ao todo:

- **288 chamadas de modelo** (`72 × 4`)

> Esse número é importante para estimar tempo total, custo de API e possíveis limites de uso dos providers.

---

## Estrutura do diretório

```text
experiments/sbrc2026_sf/
├── README.md                    # Este documento
├── manifests/                   # Manifestos declarativos da matriz experimental
├── profiles/                    # Perfis P1..P4 (1 tradutor + 3 juízes)
├── scenarios/                   # Cenários experimentais
├── scripts/                     # Runner e scripts de consolidação
├── outputs/                     # Área viva de trabalho (gerada nas execuções)
│   ├── raw/                     # Requests/responses e artefatos brutos
│   └── aggregated/              # Resultados consolidados e tabelas
├── archive/                     # Backups e rodadas antigas, quando necessário
└── paper_artifacts/             # Snapshot estável dos artefatos usados no artigo
```

### Sobre `outputs/` e `paper_artifacts/`

- `outputs/` é a **área viva de trabalho**, usada nas novas rodadas.
- `paper_artifacts/` é o **snapshot estável** dos artefatos efetivamente associados ao artigo.

Em outras palavras:

- rode novos testes em `outputs/`;
- preserve os artefatos finais do paper em `paper_artifacts/`.

> Os diretórios em `outputs/` podem ser gerados durante a execução. Eles não precisam existir previamente em um clone limpo.

---

## Perfis de pipeline

Os perfis atualmente configurados são:

- `P1`: tradutor **OpenAI**; juízes **DeepSeek, Gemini e XAI**
- `P2`: tradutor **DeepSeek**; juízes **OpenAI, Gemini e XAI**
- `P3`: tradutor **Gemini**; juízes **OpenAI, DeepSeek e XAI**
- `P4`: tradutor **XAI**; juízes **OpenAI, DeepSeek e Gemini**

Essa configuração evita **autojulgamento**, ou seja, o tradutor nunca aparece como juiz do próprio pipeline.

Os arquivos correspondentes estão em:

- `profiles/p1_openai_3judges.json`
- `profiles/p2_deepseek_3judges.json`
- `profiles/p3_gemini_3judges.json`
- `profiles/p4_xai_3judges.json`

---

## Cenários

A matriz atual utiliza seis cenários reprodutíveis:

- `cisco_uc1.json`
- `cisco_uc2.json`
- `cisco_uc3.json`
- `huawei_uc1.json`
- `huawei_uc2.json`
- `huawei_uc3.json`

Esses cenários representam três casos de uso iniciais:

- **UC1**: porta L2 em modo access
- **UC2**: porta L2 em modo tagged com VLAN não-tagged
- **UC3**: interface L3 com endereçamento IPv4

Os arquivos correspondentes estão em:

- `scenarios/cisco_uc1.json`
- `scenarios/cisco_uc2.json`
- `scenarios/cisco_uc3.json`
- `scenarios/huawei_uc1.json`
- `scenarios/huawei_uc2.json`
- `scenarios/huawei_uc3.json`

---

## Manifesto da matriz experimental

O experimento é controlado por:

`experiments/sbrc2026_sf/manifests/matrix.json`

Exemplo:

```json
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
```

### Campos principais

- `api_url`: endpoint da API usado pelo runner
- `timeout_seconds`: timeout máximo por requisição
- `repetitions`: número de repetições por combinação perfil × cenário
- `profiles`: lista de perfis usados na rodada
- `scenarios`: lista de cenários usados na rodada

---

## Pré-requisitos

Antes de executar este experimento, recomenda-se:

1. seguir o `README.md` principal da raiz do repositório;
2. configurar o arquivo `.env` com chaves válidas para os providers desejados;
3. subir a API do `dsm2cli` com Docker Compose.

---

## Fluxo recomendado

### 1. Subir a API

Na raiz do projeto:

```bash
docker compose up --build
```

Isso deve disponibilizar, entre outros endpoints:

- API: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`
- Healthcheck: `http://127.0.0.1:8000/healthz`

---

### 2. Verificar rapidamente se a API está no ar

Antes de iniciar a matriz completa, faça um teste simples:

```bash
curl -sS http://127.0.0.1:8000/healthz
```

Depois, recomenda-se testar uma chamada real de tradução:

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/cisco_uc1_baseline.json | jq
```

> `jq` é opcional e é usado apenas para formatar a saída JSON.

Se esse teste funcionar, a API está pronta para receber a matriz experimental.

---

### 3. Ajustar o manifesto, se necessário

Edite:

`experiments/sbrc2026_sf/manifests/matrix.json`

Você pode alterar:

- número de repetições;
- perfis usados;
- cenários usados;
- URL da API;
- timeout por requisição.

Exemplo para uma rodada curta:

```json
"repetitions": 1
```

Exemplo para a rodada padrão do artigo:

```json
"repetitions": 3
```

---

### 4. Executar a matriz

```bash
python3 experiments/sbrc2026_sf/scripts/run_matrix_api.py \
  --manifest experiments/sbrc2026_sf/manifests/matrix.json \
  --sleep-between 5 \
  --max-attempts 3 \
  --retry-backoff 15
```

### Parâmetros principais do runner

- `--manifest`: caminho para o manifesto JSON
- `--sleep-between`: pausa, em segundos, entre execuções bem-sucedidas
- `--max-attempts`: número máximo de tentativas por execução
- `--retry-backoff`: espera base, em segundos, entre tentativas após falhas temporárias

Esses parâmetros ajudam a reduzir problemas com:

- rate limit;
- indisponibilidade temporária;
- falhas transitórias de provedores LLM.

---

### 5. Consolidar os resultados

Após a rodada, execute:

```bash
python3 experiments/sbrc2026_sf/scripts/summarize_dsm2cli_experiment.py \
  --raw-dir experiments/sbrc2026_sf/outputs/raw \
  --out-dir experiments/sbrc2026_sf/outputs/aggregated
```

---

### 6. Encerrar os containers, quando terminar

```bash
docker compose down
```

---

## Arquivos gerados

Após a consolidação, são gerados arquivos como:

- `run_summary.csv`
- `functional_results.csv`
- `functional_results.tex`
- `telemetry_results.csv`
- `telemetry_results.tex`
- `summarize_info.txt`

por padrão em:

`experiments/sbrc2026_sf/outputs/aggregated/`

### Interpretação dos principais arquivos

#### `run_summary.csv`
Contém uma linha por execução individual.

#### `functional_results.csv`
Resumo funcional por cenário e perfil.

#### `functional_results.tex`
Tabela em LaTeX pronta para uso no artigo.

#### `telemetry_results.csv`
Resumo agregado de latência, votos e tokens por perfil.

#### `telemetry_results.tex`
Tabela em LaTeX pronta para uso no artigo.

#### `summarize_info.txt`
Informações auxiliares da consolidação, como:

- número de diretórios detectados;
- execuções completas;
- execuções mantidas após deduplicação;
- diretórios ignorados, se houver.

---

## Limpeza e nova rodada

### Limpar apenas os resultados da rodada atual

```bash
rm -rf experiments/sbrc2026_sf/outputs/raw/*
rm -rf experiments/sbrc2026_sf/outputs/aggregated/*
```

### Limpar também tabelas finais, se estiver usando `outputs/tables/`

```bash
rm -rf experiments/sbrc2026_sf/outputs/tables/*
```

---

## Fluxo recomendado para uma nova rodada

### 1. Guardar a rodada anterior, se necessário

```bash
mkdir -p experiments/sbrc2026_sf/archive
cp -r experiments/sbrc2026_sf/outputs \
      experiments/sbrc2026_sf/archive/outputs_backup_$(date +%Y%m%d_%H%M%S)
```

### 2. Limpar outputs

```bash
rm -rf experiments/sbrc2026_sf/outputs/raw/*
rm -rf experiments/sbrc2026_sf/outputs/aggregated/*
```

### 3. Ajustar `matrix.json`

Ajuste, conforme necessário:

- `repetitions`
- `profiles`
- `scenarios`
- `timeout_seconds`

### 4. Rodar novamente a matriz

```bash
python3 experiments/sbrc2026_sf/scripts/run_matrix_api.py \
  --manifest experiments/sbrc2026_sf/manifests/matrix.json \
  --sleep-between 5 \
  --max-attempts 3 \
  --retry-backoff 15
```

### 5. Consolidar novamente

```bash
python3 experiments/sbrc2026_sf/scripts/summarize_dsm2cli_experiment.py \
  --raw-dir experiments/sbrc2026_sf/outputs/raw \
  --out-dir experiments/sbrc2026_sf/outputs/aggregated
```

---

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

---

## Observações práticas

- O experimento usa a **API** como caminho principal, exercitando a ferramenta de forma próxima ao uso real.
- O `run_matrix_api.py` imprime o progresso no console, incluindo cenário, perfil, repetição, tentativas e tempo decorrido.
- O runner possui proteções para execuções longas:
  - pausa entre requisições;
  - múltiplas tentativas;
  - backoff entre tentativas.
- O script de consolidação foi ajustado para:
  - ignorar diretórios incompletos;
  - deduplicar execuções repetidas da mesma combinação;
  - gerar tabelas em CSV e LaTeX.
- Para submissão e reprodutibilidade do artigo, recomenda-se versionar `paper_artifacts/` e os resultados consolidados, mantendo `outputs/` como área de trabalho temporária.

---

## Fluxo resumido

1. Subir a API com `docker compose up --build`
2. Verificar a API com `/healthz`
3. Validar uma chamada simples em `/v1/translate`
4. Ajustar `matrix.json`, se necessário
5. Rodar a matriz com `run_matrix_api.py`
6. Consolidar com `summarize_dsm2cli_experiment.py`
7. Usar os arquivos em `outputs/aggregated/`
8. Congelar os artefatos finais em `paper_artifacts/`