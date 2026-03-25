# dsm2cli: DSM → CLI translator com avaliação semântica estrita via múltiplos juízes LLM.
[![Licença](https://img.shields.io/badge/License-GNU%20GPL-blue)](https://opensource.org/licenses/GNU)

### Objetivo:
Este repositório tem como objetivo (...)

### Resumo do Artigo:
(...)

---

# Estrutura do README.md

Este README.md está organizado nas seguintes seções:

1.  **Título, Objetivo e Resumo:** Título do projeto, objetivo do artefato e resumo do artigo.
2.  **Estrutura do README.md:** A presente estrutura.
3.  **Selos considerados:** Lista dos Selos a serem considerados no processo de avaliação.
4.  **Informações básicas:** Descrição dos componentes e requisitos mínimos para a execução do experimento.
5.  **Dependências:** Informação sobre as dependências necessárias.
6.  **Preocupações com segurança:** Lista das considerações e preocupações com a segurança.
7.  **Instalação:** Relação de opções para a realização do experimento, bem como as instruções individuais de cada opção.
8.  **Teste mínimo:** Instruções para a execução das simulações.
9.  **Experimentos:** Informações de replicação das reivindicações.
10. **Ambiente de teste:** Ambientes que foram usados em testes.
11. **Licença:** Informações sobre a licença do projeto.

# Selos Considerados

Os selos considerados por este trabalho são:
- Artefatos Disponíveis (SeloD)
- Artefatos Funcionais (SeloF)
- Artefatos Sustentáveis (SeloS)
- Experimentos Reprodutíveis (SeloR)

---

# Informações básicas

## Estrutura básica do repositório

```
.
├── apps                # Diretório com os arquivos de entrada da ferramenta
│     ├── api           # Diretório com as definições referentes à API
│     └── ui            # Diretório com os arquivos da versão Web
├── Dockerfile          # Arquivo de montagem da versão em Docker
├── dsm2cli             # Diretório base das funções da ferramenta
│     ├── judge         # Diretório com os arquivos referentes aos juízes LLMs
│     ├── llm           # Diretório com os arquivos referentes aos conectores das LLMs
│     ├── prompts       # Diretório com os arquivos referentes aos prompts das LLMs
│     └── translator    # Diretório com os arquivos referentes aos tradutores
├── examples            # Diretório com os arquivos exemplo
│     ├── dsms          # Diretório com os DSMs exemplo
│     ├── llm_profiles  # Diretório com os arquivos de perfis de LLMs de exemplo
│     ├── payloads      # Diretório com os arquivos de exemplos de payload
│     ├── pipelines     # Diretório com os arquivos de exemplos de pipeline
│     ├── requests      # Diretório com os arquivos de requisições exemplo
│     └── vendors       # Diretório com os arquivos de perfis fabricantes de exemplo
├── README.md           # O presente README.md
├── requirements.txt    # Arquivo com as definições de dependências Python do projeto
├── scripts             # Diretório do catálogo de scripts
└── tests               # Diretório com as unidades de teste
```

## Configuração (.env)

Crie um arquivo `.env` na raiz do projeto.

## Providers suportados (OpenAI / DeepSeek / Gemini / xAI)

```bash
# OpenAI
OPENAI_API_KEY=**************
OPENAI_BASE_URL=https://api.openai.com/v1

# DeepSeek
DEEPSEEK_API_KEY=**************
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1

# Gemini (OpenAI-compatible)
GEMINI_API_KEY=**************
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/

# xAI / Grok (OpenAI-compatible)
XAI_API_KEY=**************
XAI_BASE_URL=https://api.x.ai/v1
```

> [!IMPORTANT]  
> Não são fornecidas chaves de API neste projeto. É necessário inserir chaves de API válidas e com disponibilidade de tokens para a execução dos experimentos.

## Timeout (opcional)

```bash
DSM2CLI_LLM_TIMEOUT_S=120
```

## Debug (opcional)

```bash
DSM2CLI_DEBUG=1
```

## CORS (opcional)

Por padrão, a API permite CORS para qualquer origem (`*`) (MVP demo).  
Para restringir, defina origens permitidas (separadas por vírgula):

```bash
DSM2CLI_CORS_ORIGINS=http://127.0.0.1:8080,http://localhost:8080
```

---

## Logs (ativados por padrão)

Logs são salvos automaticamente em:

```
logs/
```

Configuração opcional:

```bash
DSM2CLI_DISABLE_LOGS=1
DSM2CLI_LOG_DIR=logs
```

## Estrutura de logs

### Execução individual

```
logs/
  runs/
    <RUN_ID>/
      meta.json
      request.json
      response.json
      summary.json
      timing.json
```

### Execução em batch

```
logs/
  batches/
    <BATCH_ID>/
      batch_summary.json
      batch_summary.csv
      manifest.json
```

## Estrutura de exemplos

O diretório `examples/` é organizado para evidenciar a “plugabilidade” do dsm2cli:

- `examples/vendors/`: descrições de dispositivos (bloco `device`)
- `examples/dsms/`: intenções em DSM (bloco `dsm`)
- `examples/requests/`: **Execution Requests** completos (`device + dsm + translator + judges`)
- `examples/llm_profiles/`: **profiles** reutilizáveis de LLM (provider/model/params)
- `examples/pipelines/`: **pipelines** (presets) que combinam profiles e número de juízes

> Observação: o core do dsm2cli trata `interface.name` (e demais identificadores) como **string opaca**.  
> Em uso real, a integridade desses valores é responsabilidade da Fonte de Verdade (NSoT) e do inventário.

---

# Dependências

Neste repositório, as dependências de **core + API + testes** foram consolidadas em um único `requirements.txt` para simplificar.

## requirements.txt (core + api + dev)

```txt
# Core validation
pydantic>=2.6.0

# HTTP client (para chamadas futuras a LLM providers)
httpx>=0.27.0

# Environment variables (.env support)
python-dotenv>=1.0.1

# Optional (recommended for type hints & tooling)
typing-extensions>=4.9.0

# API
fastapi>=0.110.0
uvicorn>=0.27.0

# Dev/test dependencies (keep it small)
pytest>=8.0.0
```

---

# Preocupações com segurança

Não há elementos que levantem preocupações com segurança no presente repositório.

---

# Instalação

```bash
git clone https://gitlab.com/net2d-community/dsm2cli.git
cd dsm2cli/

python3 -m venv env_dsm2cli
source env_dsm2cli/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

Opcional (para rodar testes):

```bash
pytest -q
```

---

# Teste mínimo

(...)

---

# Experimentos

### 1) Stub (offline)

Executa um DSM usando implementações stub (sem chamar LLMs):

```bash
python -m scripts.run_stub_example examples/dsms/uc1_access.json
```

### 2) LLM via script (Execution Request completo)

Recomendado: use arquivos em `examples/requests/`.

Exemplo (Cisco UC1, baseline):

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json
```

Exemplo (Juniper UC3, baseline):

```bash
python -m scripts.run_llm_example examples/requests/juniper_uc3_baseline.json
```

### 3) Parametrizando via CLI (sobrescreve o request)

Você pode sobrescrever provider/model/temperaturas por flags (isso substitui o que estiver no JSON):

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --translator-provider openai --translator-model gpt-5   --judge-provider deepseek --judge-model deepseek-chat   --judges 3
```

Ajustar temperaturas:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --translator-temperature 0.7   --judge-temperature 0.0
```

### 4) Presets de LLM (profiles) e pipelines

Para facilitar experimentos sem editar múltiplos arquivos em `examples/requests/`, o `run_llm_example.py` suporta:

- **Profiles** (presets de modelo/temperatura) em `examples/llm_profiles/`
- **Pipelines** (presets que combinam translator+judge+quantidade de juízes) em `examples/pipelines/`

### Rodar com pipeline preset

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --pipeline baseline_1judge
```

Exemplo com 3 juízes:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --pipeline robust_3judges
```

### Rodar com profile (sem pipeline)

Trocar apenas o translator por profile:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --translator-profile openai_gpt5
```

Trocar apenas o judge por profile:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --judge-profile deepseek_chat --judges 3
```

### Precedência (do mais forte para o mais fraco)

1) flags explícitas (`--translator-provider`, `--judge-model`, etc.)  
2) presets (`--pipeline`, `--translator-profile`, `--judge-profile`)  
3) valores já presentes no JSON do request (`examples/requests/*.json`)  
4) defaults do script

## Montando uma Execution Request a partir de vendor + dsm

Você pode montar um JSON final e rodar o script:

```bash
python - <<'PY' > /tmp/dsm2cli_request.json
import json

device = json.load(open("examples/vendors/cisco.json"))
dsm = json.load(open("examples/dsms/uc1_access.json"))

req = {
  "device": device,
  "dsm": dsm,
  "translator": {
    "role": "translator",
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "params": {"temperature": 0.2},
  },
  "judges": [
    {
      "role": "judge1",
      "provider": "deepseek",
      "model": "deepseek-chat",
      "params": {"temperature": 0.0},
    }
  ]
}

print(json.dumps(req, indent=2, ensure_ascii=False))
PY

python -m scripts.run_llm_example /tmp/dsm2cli_request.json
```

## Batch Mode

Executar todos os JSONs sob um diretório (recursivo):

```bash
python -m scripts.run_llm_example --batch-dsm-dir examples/requests
```

---

# Web API (FastAPI)

A API recebe um POST com o mesmo JSON de Execution Request usado em `examples/requests/`.

## Rodando localmente

```bash
uvicorn apps.api.main:app --reload --host 0.0.0.0 --port 8000
```

Endpoints:

- `GET /healthz`
- `POST /v1/translate`
- Swagger: `http://127.0.0.1:8000/docs`

Exemplo com `curl`:

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate"   -H "Content-Type: application/json"   --data @examples/requests/cisco_uc1_baseline.json | jq
```

> [!NOTE]
> Observação: `--pipeline` / `--translator-profile` / `--judge-profile` são recursos do **script CLI**.
> Na API, os modelos e juízes devem estar explícitos no JSON enviado (Execution Request).

# Docker (build + run)

Build:

```bash
docker build -t dsm2cli-api:dev .
```

Run (recomendado usar o `.env`):

```bash
docker run --rm -p 8000:8000 --env-file .env dsm2cli-api:dev
```

Testar:

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate"   -H "Content-Type: application/json"   --data @examples/requests/cisco_uc1_baseline.json | jq
```

---

# Docker Compose (API + UI)

Para subir **API + UI** juntos (2 serviços), use o `docker-compose.yml` na raiz do repositório.

## Subir os serviços

```bash
docker compose up --build
```

Serviços e portas:

- UI: `http://127.0.0.1:8080`
- API: `http://127.0.0.1:8000`
- Swagger da API: `http://127.0.0.1:8000/docs`
- Healthcheck: `http://127.0.0.1:8000/healthz`

> [!NOTE]
> A UI (porta 8080) chama a API (porta 8000).  
> Certifique-se de que o arquivo `.env` está presente na raiz do projeto, pois o serviço da API lê as chaves dos providers por ele.

## Testar via curl (API)

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate"   -H "Content-Type: application/json"   --data @examples/requests/cisco_uc1_baseline.json | jq
```

---
## UI (presets via examples/)

A UI lê presets diretamente de `examples/` (mounted no container da UI).

Antes de subir a UI, gere o catálogo:

```bash
python -m scripts.build_ui_catalog
```

Depois suba com Docker Compose:

```bash
docker compose up --build
```

Acesse:

- UI: http://127.0.0.1:8080
- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs


---
## Parar os serviços

```bash
docker compose down
```

---

# Controle de Logs via CLI

Desativar logs:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json --no-logs
```

Alterar diretório:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --log-dir my_custom_logs
```

---

# Ambiente de teste
Para referência, a instalação e os experimentos foram executados em ambiente com as seguintes características:

***Hardware:*** Processador: AMD Ryzen 5 5500X, Memória RAM: 16GB DDR4, Armazenamento SSD.
***Software (Pincipal):*** Sistema Operacional: Tbuntu 24.04 LTS, Python 3.11 e módulo VENV e Docker Engine 29.2

---

# LICENSE

Este projeto está licenciado sob a Licença GNU General Public License v3.0 - veja o arquivo [LICENSE](LICENSE) para mais detalhes.
