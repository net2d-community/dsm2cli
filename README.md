## Instalação (dev)
```bash
git clone https://gitlab.com/net2d-community/dsm2cli.git
cd dsm2cli/

python -m venv env_dsm2cli
source env_dsm2cli/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```
## Configuração (.env)

Crie um arquivo .env na raiz do projeto:
```
OPENAI_API_KEY=**************
DEEPSEEK_API_KEY=***************
OPENAI_BASE_URL=https://api.openai.com/v1
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
```

# (Opcional) Ajuste de timeout para chamadas LLM (segundos)
```
DSM2CLI_LLM_TIMEOUT_S=120

# (Opcional) Debug local (não use em produção)
DSM2CLI_DEBUG=1
```
## Modos de execução

### 1) Stub (sem LLM)
```bash
python -m scripts.run_stub_example examples/cisco/uc1_access.json
```
### 2) Com LLM (OpenAI como translator + DeepSeek como judge)
```bash
python -m scripts.run_llm_example examples/cisco/uc1_access.json
```
### 3) Parametrizando modelos

# Exemplo: usar DeepSeek para translator e judge
```bash
python -m scripts.run_llm_example examples/cisco/uc1_access.json \
  --translator-provider deepseek --translator-model deepseek-chat \
  --judge-provider deepseek --judge-model deepseek-chat
```

# Exemplo: escolher modelos e número de juízes
```bash
python -m scripts.run_llm_example examples/cisco/uc1_access.json \
  --translator-provider openai --translator-model gpt-5 \
  --judge-provider deepseek --judge-model deepseek-chat \
  --judges 3
```
# Exemplo: ajustar temperaturas (observação: alguns modelos podem ignorar ou rejeitar certos valores)
```bash
python -m scripts.run_llm_example examples/cisco/uc1_access.json \
  --translator-temperature 1.0 \
  --judge-temperature 0.0
```