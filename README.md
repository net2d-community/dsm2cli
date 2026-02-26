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
pytest -q
```

---

# Dependências (requirements*)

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

## CORS (opcional)

Por padrão, a API permite CORS para qualquer origem (`*`) (MVP demo).
Para restringir, defina origens permitidas (separadas por vírgula):

```bash
DSM2CLI_CORS_ORIGINS=http://127.0.0.1:8080,http://localhost:8080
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

## 2) LLM via script (execution request completo em JSON)

A forma recomendada é usar arquivos em `examples/requests/`, que já incluem:

- `device`
- `dsm`
- `translator` (provider/model/params)
- `judges` (lista de juízes)

Exemplo (Cisco UC1: Gemini translator + DeepSeek judge):

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_access_translator_gemini_judge_deepseek.json
```

Exemplo (Huawei UC2: xAI translator + 3 juízes):

```bash
python -m scripts.run_llm_example examples/requests/huawei_uc2_trunk_translator_xai_judges_deepseek_gemini_openai.json
```

## 3) Parametrizando via CLI (sobrescreve o request)

Você pode sobrescrever provider/model/temperaturas por flags (isso substitui o que estiver no JSON):

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_access_translator_gemini_judge_deepseek.json \
  --translator-provider openai --translator-model gpt-5 \
  --judge-provider deepseek --judge-model deepseek-chat \
  --judges 3
```

Ajustar temperaturas:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_access_translator_gemini_judge_deepseek.json \
  --translator-temperature 0.7 \
  --judge-temperature 0.0
```

---

# Batch Mode

Executar todos os JSONs sob um diretório (recursivo):

```bash
python -m scripts.run_llm_example --batch-dsm-dir examples/requests
```

Exemplo completo com sobrescrita por CLI:

```bash
python -m scripts.run_llm_example --batch-dsm-dir examples/requests \
  --translator-provider openai --translator-model gpt-5 \
  --judge-provider deepseek --judge-model deepseek-chat \
  --judges 3
```

---

# Web API (FastAPI)

A API encapsula o core do `dsm2cli` e recebe um POST com o mesmo JSON de execution request usado em `examples/requests/`.

## Rodando localmente com uvicorn (dev)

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
  --data @examples/requests/cisco_uc1_access_translator_gemini_judge_deepseek.json | jq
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
  --data @examples/requests/cisco_uc1_access_translator_gemini_judge_deepseek.json | jq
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

> A UI (porta 8080) chama a API (porta 8000).  
> Certifique-se de que o arquivo `.env` está presente na raiz do projeto, pois o serviço da API lê as chaves dos providers por ele.

## Testar via curl (API)

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/cisco_uc1_access_translator_gemini_judge_deepseek.json | jq
```

## Parar os serviços

```bash
docker compose down
```

---

# Controle de Logs via CLI

Desativar logs:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_access_translator_gemini_judge_deepseek.json --no-logs
```

Alterar diretório:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_access_translator_gemini_judge_deepseek.json \
  --log-dir my_custom_logs
```

---

# Observações

- Julgamento semântico estrito (sem assumir estado prévio).
- Responses API-ready via `model_dump(mode="json")`.
- Erros estruturados (`translation.error` e `vote.error`) e consolidados em `response.errors`.
- Logs determinísticos com fingerprint SHA256 do request.
- Batch referencia execuções individuais já salvas em `logs/runs/`.