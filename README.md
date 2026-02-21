# dsm2cli

DSM → CLI translator com avaliação semântica estrita via múltiplos
juízes LLM.

------------------------------------------------------------------------

# Instalação (dev)

``` bash
git clone https://gitlab.com/net2d-community/dsm2cli.git
cd dsm2cli/

python -m venv env_dsm2cli
source env_dsm2cli/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

------------------------------------------------------------------------

# Configuração (.env)

Crie um arquivo `.env` na raiz do projeto:

``` bash
OPENAI_API_KEY=**************
DEEPSEEK_API_KEY=***************

OPENAI_BASE_URL=https://api.openai.com/v1
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
```

## Timeout (opcional)

``` bash
DSM2CLI_LLM_TIMEOUT_S=120
```

## Debug (opcional)

``` bash
DSM2CLI_DEBUG=1
```

------------------------------------------------------------------------

# Logs (ativados por padrão)

Logs são salvos automaticamente em:

    logs/

Configuração opcional:

``` bash
DSM2CLI_DISABLE_LOGS=1
DSM2CLI_LOG_DIR=logs
```

## Estrutura de logs

### Execução individual

    logs/
      runs/
        <RUN_ID>/
          meta.json
          request.json
          response.json
          summary.json
          timing.json

### Execução em batch

    logs/
      batches/
        <BATCH_ID>/
          batch_summary.json
          batch_summary.csv
          manifest.json

------------------------------------------------------------------------

# Modos de Execução

## 1) Stub

``` bash
python -m scripts.run_stub_example examples/dsm/cisco/uc1_access.json
```

## 2) LLM (default: OpenAI translator + DeepSeek judge)

``` bash
python -m scripts.run_llm_example examples/dsm/cisco/uc1_access.json
```

## 3) Parametrizando modelos

### DeepSeek como translator e judge

``` bash
python -m scripts.run_llm_example examples/dsm/cisco/uc1_access.json \
  --translator-provider deepseek --translator-model deepseek-chat \
  --judge-provider deepseek --judge-model deepseek-chat
```

### Escolher modelos e número de juízes

``` bash
python -m scripts.run_llm_example examples/dsm/cisco/uc1_access.json \
  --translator-provider openai --translator-model gpt-5 \
  --judge-provider deepseek --judge-model deepseek-chat \
  --judges 3
```

### Ajustar temperaturas

``` bash
python -m scripts.run_llm_example examples/dsm/cisco/uc1_access.json \
  --translator-temperature 1.0 \
  --judge-temperature 0.0
```

------------------------------------------------------------------------

# Batch Mode

Executar todos os DSMs sob um diretório:

``` bash
python -m scripts.run_llm_example --batch-dsm-dir examples/dsm
```

Exemplo completo:

``` bash
python -m scripts.run_llm_example --batch-dsm-dir examples/dsm \
  --translator-provider openai --translator-model gpt-5 \
  --judge-provider deepseek --judge-model deepseek-chat \
  --judges 3
```

------------------------------------------------------------------------

# Controle de Logs via CLI

Desativar logs:

``` bash
python -m scripts.run_llm_example examples/dsm/cisco/uc1_access.json --no-logs
```

Alterar diretório:

``` bash
python -m scripts.run_llm_example examples/dsm/cisco/uc1_access.json \
  --log-dir my_custom_logs
```

------------------------------------------------------------------------

# Observações

-   Julgamento semântico estrito (sem assumir estado prévio).
-   Logs determinísticos com hash SHA256 do request.
-   Batch referencia execuções individuais já salvas em `logs/runs/`.