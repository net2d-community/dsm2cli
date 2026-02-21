# dsm2cli

DSM → CLI translator com avaliação semântica estrita via múltiplos juízes LLM.

---

# Instalação (dev)

```bash
git clone https://gitlab.com/net2d-community/dsm2cli.git
cd dsm2cli/

python -m venv env_dsm2cli
source env_dsm2cli/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

Opcional (para rodar testes):

```bash
pip install -r requirements-dev.txt
pytest -q
```

Opcional (para rodar a Web API localmente):

```bash
pip install -r requirements-api.txt
```

---

# Dependências (requirements*)

O projeto usa **3 arquivos** de dependências:

- `requirements.txt`: dependências do **core** (`dsm2cli` + scripts).
- `requirements-dev.txt`: dependências de **desenvolvimento/testes**.
- `requirements-api.txt`: dependências da **Web API (FastAPI)**.

> Observação: em branches antigas esses arquivos podem não existir. Se for o seu caso, crie-os conforme abaixo.

## requirements.txt (core)

Este arquivo já existe no repositório. Se você estiver montando uma cópia do projeto do zero, ele deve conter (no mínimo) as dependências do core (ex.: `pydantic`, `httpx`, `python-dotenv`, etc.).
Use o `requirements.txt` do repositório como referência base.

## requirements-dev.txt (testes)

Crie `requirements-dev.txt` com:

```txt
pytest>=8.0.0
```

## requirements-api.txt (FastAPI)

Crie `requirements-api.txt` com:

```txt
fastapi>=0.110.0
uvicorn[standard]>=0.27.0
```

---
# Configuração (.env)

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

## Timeout (opcional)

```bash
DSM2CLI_LLM_TIMEOUT_S=120
```

## Debug (opcional)

```bash
DSM2CLI_DEBUG=1
```

---

# Logs (ativados por padrão)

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

---

# Modos de Execução

## 1) Stub (offline)

Executa um exemplo usando implementações stub (sem chamar LLMs):

```bash
python -m scripts.run_stub_example examples/dsm/cisco/uc1_access.json
```

## 2) LLM via script (payload completo em JSON)

A forma recomendada é usar arquivos em `examples/payloads/`, que já incluem:

- `device`
- `dsm`
- `translator` (provider/model/params)
- `judges` (lista de juízes)

Exemplo (Cisco UC1: Gemini translator + DeepSeek judge):

```bash
python -m scripts.run_llm_example examples/payloads/cisco_uc1_access_translator_gemini_judge_deepseek.json
```

Exemplo (Huawei UC2: xAI translator + 3 juízes):

```bash
python -m scripts.run_llm_example examples/payloads/huawei_uc2_trunk_translator_xai_judges_deepseek_gemini_openai.json
```

## 3) Parametrizando via CLI (sobrescreve o payload)

Você pode sobrescrever provider/model/temperaturas por flags (isso substitui o que estiver no JSON):

```bash
python -m scripts.run_llm_example examples/payloads/cisco_uc1_access_translator_gemini_judge_deepseek.json \
  --translator-provider openai --translator-model gpt-5 \
  --judge-provider deepseek --judge-model deepseek-chat \
  --judges 3
```

Ajustar temperaturas:

```bash
python -m scripts.run_llm_example examples/payloads/cisco_uc1_access_translator_gemini_judge_deepseek.json \
  --translator-temperature 0.7 \
  --judge-temperature 0.0
```

---

# Batch Mode

Executar todos os JSONs sob um diretório (recursivo):

```bash
python -m scripts.run_llm_example --batch-dsm-dir examples/payloads
```

Exemplo completo com sobrescrita por CLI:

```bash
python -m scripts.run_llm_example --batch-dsm-dir examples/payloads \
  --translator-provider openai --translator-model gpt-5 \
  --judge-provider deepseek --judge-model deepseek-chat \
  --judges 3
```

---

# Web API (FastAPI)

A API encapsula o core do `dsm2cli` e recebe um POST com o mesmo payload JSON usado em `examples/payloads/`.

## Rodando localmente com uvicorn (dev)

Instalar dependências da API:

```bash
pip install -r requirements-api.txt
```

Subir o servidor:

```bash
uvicorn apps.api.main:app --reload --host 0.0.0.0 --port 8000
```

Endpoints:

- Healthcheck: `GET /healthz`
- Tradução: `POST /v1/translate`
- Swagger: `http://127.0.0.1:8000/docs`

Exemplo com `curl`:

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/payloads/cisco_uc1_access_translator_gemini_judge_deepseek.json | jq
```

Nota: o servidor precisa acessar as variáveis do `.env` para habilitar os providers (OPENAI/DEEPSEEK/GEMINI/XAI).

---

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
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/payloads/cisco_uc1_access_translator_gemini_judge_deepseek.json | jq
```
